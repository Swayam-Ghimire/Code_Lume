from __future__ import annotations

import json
import logging
from typing import Any

from sqlalchemy.orm import Session

from app.llm.base import ProviderError
from app.llm.factory import get_provider
from app.llm.prompt_templates import build_concept_detection_prompt, build_concept_detail_prompt
from app.repositories import topic_repo
from app.schemas.explainer import ConceptDetailOutput, ConceptItem, ExplainerOutput

logger = logging.getLogger(__name__)


def _parse_llm_json(text: str) -> dict[str, Any]:
    if "<think>" in text and "</think>" in text:
        text = text.split("</think>", 1)[1]
    cleaned = text.strip()
    if "```json" in cleaned:
        cleaned = cleaned.split("```json", 1)[1].split("```", 1)[0].strip()
    elif "```" in cleaned:
        cleaned = cleaned.split("```", 1)[1].split("```", 1)[0].strip()
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start == -1 or end <= start:
        raise ValueError(f"No JSON found in: {cleaned[:200]}")
    return json.loads(cleaned[start : end + 1])


async def analyze_code(code: str, language: str, db: Session) -> ExplainerOutput:
    provider = get_provider()
    if provider is None:
        return ExplainerOutput(
            explanation=None, concepts=[], language=language,
            error="AI features are not configured. Set LLM_PROVIDER in your .env file.",
        )
    valid_slugs = topic_repo.get_all_slugs_for_language(db, language)
    prompt = build_concept_detection_prompt(code, language, valid_slugs)
    try:
        raw = await provider.generate_explanation(
            code=code, trace=[], complexity="", language=language, prompt_override=prompt
        )
    except ProviderError as exc:
        logger.warning("Explainer failed [%s]: %s", exc.provider_name, exc)
        return ExplainerOutput(explanation=None, concepts=[], language=language, error=str(exc))
    except Exception as exc:
        logger.error("Explainer unexpected error: %s", exc, exc_info=True)
        return ExplainerOutput(explanation=None, concepts=[], language=language, error="Unexpected error.")

    try:
        data = _parse_llm_json(raw)
    except (ValueError, json.JSONDecodeError):
        return ExplainerOutput(
            explanation=raw.strip() or None, concepts=[], language=language,
            error="Could not parse concept data from AI response.",
        )

    concepts = [
        ConceptItem(
            name=item.get("name", ""),
            description=item.get("description", ""),
            syntax_example=item.get("syntax_example") or None,
            topic_slug=item.get("topic_slug") or None,
        )
        for item in data.get("concepts", [])
        if isinstance(item, dict) and item.get("name") and item.get("description")
    ]
    return ExplainerOutput(explanation=data.get("explanation") or None, concepts=concepts, language=language)


async def explain_concept(concept_name: str, language: str, db: Session) -> ConceptDetailOutput:
    provider = get_provider()
    if provider is None:
        return ConceptDetailOutput(
            name=concept_name,
            description="AI features are not configured. Set LLM_PROVIDER in your .env file.",
            language=language,
        )
    valid_slugs = topic_repo.get_all_slugs_for_language(db, language)
    prompt = build_concept_detail_prompt(concept_name, language, valid_slugs)
    try:
        raw = await provider.generate_explanation(
            code="", trace=[], complexity="", language=language, prompt_override=prompt
        )
        data = _parse_llm_json(raw)
        return ConceptDetailOutput(
            name=data.get("name") or concept_name,
            description=data.get("description") or "",
            syntax_example=data.get("syntax_example") or None,
            code_example=data.get("code_example") or None,
            language=language,
            topic_slug=data.get("topic_slug") or None,
        )
    except (ProviderError, ValueError, json.JSONDecodeError, Exception) as exc:
        logger.warning("Concept detail failed: %s", exc)
        return ConceptDetailOutput(
            name=concept_name,
            description="Could not generate explanation.",
            language=language,
        )
