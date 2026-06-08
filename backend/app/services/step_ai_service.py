"""Step-level AI enrichment for execution traces."""

from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Any

from app.llm.base import ProviderError
from app.llm.factory import get_provider
from app.llm.prompt_templates import build_step_explanations_prompt

logger = logging.getLogger(__name__)

_STEP_BATCH_SIZE = 15
_THROTTLE_DELAY = 1.0


def _extract_json(text: str) -> dict[str, Any]:
    """Extract JSON from an LLM response that may include code fences or 'thinking' tags."""
    # Remove <think> blocks if present (common in reasoning models)
    if "<think>" in text and "</think>" in text:
        parts = text.split("</think>", 1)
        text = parts[1]

    cleaned = text.strip()
    if "```json" in cleaned:
        cleaned = cleaned.split("```json", 1)[1].split("```", 1)[0].strip()
    elif "```" in cleaned:
        cleaned = cleaned.split("```", 1)[1].split("```", 1)[0].strip()

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("No JSON object found in AI response.")

    content = cleaned[start : end + 1]
    try:
        return json.loads(content)
    except json.JSONDecodeError as e:
        print(f"[step_ai] JSON Decode Error: {e}. Content: {content[:200]}...")
        raise


def _normalize_step_index(value: Any) -> int | None:
    try:
        return int(value)
    except Exception:
        return None


async def _generate_chunk_map(
    provider,
    code: str,
    chunk: list[dict],
    language: str,
    complexity: str,
) -> dict[int, str]:
    prompt = build_step_explanations_prompt(code, chunk, language)
    raw = await provider.generate_explanation(
        code=code,
        trace=chunk,
        complexity=complexity,
        language=language,
        prompt_override=prompt,
    )

    payload = _extract_json(raw)
    items = payload.get("step_explanations", [])
    if not isinstance(items, list):
        raise ValueError("AI response did not contain a step_explanations list.")

    result: dict[int, str] = {}
    for local_index, item in enumerate(items):
        if not isinstance(item, dict):
            continue
        idx = _normalize_step_index(item.get("step_index"))
        explanation = item.get("ai_explanation") or item.get("explanation")
        if idx is None or idx < 0 or idx >= len(chunk):
            idx = local_index
        if not isinstance(explanation, str) or not explanation.strip():
            continue
        result[idx] = explanation.strip()
    return result


async def build_step_ai_map(
    code: str,
    trace: list[dict],
    language: str,
    complexity: str,
) -> dict[int, str]:
    """
    Generate AI explanations for each step in the trace.
    """
    provider = get_provider()
    if provider is None or not trace:
        return {}

    step_map: dict[int, str] = {}
    for start in range(0, len(trace), _STEP_BATCH_SIZE):
        chunk = trace[start : start + _STEP_BATCH_SIZE]
        try:
            # Throttle requests to stay under RPM limits
            if start > 0:
                await asyncio.sleep(_THROTTLE_DELAY)

            chunk_map = await _generate_chunk_map(provider, code, chunk, language, complexity)
            for idx, explanation in chunk_map.items():
                step_map[start + idx] = explanation

        except ProviderError as exc:
            # If we hit a rate limit (429), stop the entire batch immediately
            if "429" in str(exc) or "rate limit" in str(exc).lower():
                logger.error("Rate limit reached (429). Aborting AI enrichment to save credits.")
                break
            logger.warning("Step AI enrichment failed for chunk %s: %s", start, exc)
        except Exception as exc:
            logger.warning("Step AI enrichment failed for chunk %s: %s", start, exc)

    return step_map


def enrich_trace_with_ai(trace: list[dict], step_map: dict[int, str]) -> list[dict]:
    """Attach ai_explanation and step_index to every trace step."""
    enriched: list[dict] = []
    for idx, step in enumerate(trace):
        item = dict(step)
        item["step_index"] = idx
        if idx in step_map:
            item["ai_explanation"] = step_map[idx]
        enriched.append(item)
    return enriched
