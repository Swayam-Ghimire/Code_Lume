"""
AI Service — orchestrates LLM explanation generation.

This module is the single point of contact between the analysis pipeline
and the LLM layer. It handles:
  - Provider selection via the factory
  - Graceful degradation when AI is unavailable or fails
  - Persistence of AI explanations in the ai_responses table
  - Logging of provider errors without crashing the analysis

Call generate_ai_explanation() from analysis_service.py exactly as before.
The function signature is unchanged — nothing else needs updating.
"""

from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from app.llm.factory import get_provider
from app.llm.base import ProviderError
from app.models.ai_response import AIResponse

logger = logging.getLogger(__name__)


async def generate_ai_explanation(
    code: str,
    trace: list[dict],
    complexity: str,
    language: str = "python",
    db: Session | None = None,
    analysis_id: int | None = None,
) -> str | None:
    """
    Generate an AI-powered explanation of the code execution.

    Returns the explanation string on success.
    Returns None (never raises) if:
      - No provider is configured (LLM_PROVIDER not set)
      - Provider call fails (network error, bad API key, timeout)
      - Provider returns empty content

    If db and analysis_id are provided, persists the explanation in
    the ai_responses table. This is optional — callers may omit them.

    Parameter changes from Phase 3 placeholder:
      - Added 'language' (was missing — needed for prompt context)
      - Added 'db' and 'analysis_id' (optional — for persistence)
    """
    provider = get_provider()

    if provider is None:
        logger.debug("AI explanation skipped: LLM_PROVIDER not configured.")
        return None

    try:
        explanation = await provider.generate_explanation(
            code=code,
            trace=trace,
            complexity=complexity,
            language=language,
        )
    except ProviderError as exc:
        logger.warning(
            "AI explanation failed [provider=%s]: %s",
            exc.provider_name or provider.provider_name,
            exc,
        )
        return None
    except Exception as exc:
        logger.error("AI explanation unexpected error: %s", exc, exc_info=True)
        return None

    # Persist to ai_responses table if we have a DB session and analysis ID
    if db is not None and analysis_id is not None and explanation:
        try:
            ai_record = AIResponse(
                analysis_id=analysis_id,
                ai_explanation=explanation,
            )
            db.add(ai_record)
            db.commit()
        except Exception as exc:
            logger.warning("Failed to persist AI explanation to DB: %s", exc)
            db.rollback()

    return explanation


async def get_provider_status() -> dict:
    """
    Return the current AI provider status.
    Used by GET /code/ai-status to tell the frontend if AI is configured.
    """
    provider = get_provider()

    if provider is None:
        return {
            "configured": False,
            "provider": None,
            "model": None,
            "healthy": False,
            "message": "AI features are not configured. Set LLM_PROVIDER in your .env file.",
        }

    healthy = await provider.health_check()

    from app.core.config import settings
    return {
        "configured": True,
        "provider": provider.provider_name,
        "model": settings.LLM_MODEL or "default",
        "healthy": healthy,
        "message": "AI features are active." if healthy else (
            f"Provider '{provider.provider_name}' is configured but not reachable. "
            f"Check your API key and network connection."
        ),
    }
