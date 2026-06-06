"""
Tests for the AI service and LLM provider layer.

These tests use mocking — they do not call real LLM APIs.
Real provider integration is tested manually using .env configuration.
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.services.ai_service import generate_ai_explanation, get_provider_status
from app.llm.base import ProviderError


# ── generate_ai_explanation ────────────────────────────────────────────────────

async def test_ai_explanation_no_provider():
    """Returns None when no provider is configured."""
    with patch("app.services.ai_service.get_provider", return_value=None):
        result = await generate_ai_explanation(
            code="x = 5",
            trace=[{"type": "STEP", "line": 1, "code": "x = 5",
                    "variables": {"x": 5}, "explanation": "assigned x", "output": None}],
            complexity="O(1)",
            language="python",
        )
    assert result is None


async def test_ai_explanation_success():
    """Returns explanation string when provider succeeds."""
    mock_provider = AsyncMock()
    mock_provider.generate_explanation = AsyncMock(return_value="This code assigns x to 5.")

    with patch("app.services.ai_service.get_provider", return_value=mock_provider):
        result = await generate_ai_explanation(
            code="x = 5",
            trace=[],
            complexity="O(1)",
            language="python",
        )
    assert result == "This code assigns x to 5."
    mock_provider.generate_explanation.assert_called_once()


async def test_ai_explanation_provider_error_returns_none():
    """Returns None (does not raise) when provider raises ProviderError."""
    mock_provider = AsyncMock()
    mock_provider.provider_name = "openai"
    mock_provider.generate_explanation = AsyncMock(
        side_effect=ProviderError("Rate limit exceeded", provider_name="openai")
    )

    with patch("app.services.ai_service.get_provider", return_value=mock_provider):
        result = await generate_ai_explanation(
            code="x = 5",
            trace=[],
            complexity="O(1)",
            language="python",
        )
    assert result is None


async def test_ai_explanation_unexpected_error_returns_none():
    """Returns None (does not raise) on completely unexpected errors."""
    mock_provider = AsyncMock()
    mock_provider.provider_name = "openai"
    mock_provider.generate_explanation = AsyncMock(
        side_effect=RuntimeError("Something exploded")
    )

    with patch("app.services.ai_service.get_provider", return_value=mock_provider):
        result = await generate_ai_explanation(
            code="x = 5", trace=[], complexity="O(1)", language="python",
        )
    assert result is None


# ── get_provider_status ────────────────────────────────────────────────────────

async def test_provider_status_not_configured():
    """Returns configured=False when no provider set."""
    with patch("app.services.ai_service.get_provider", return_value=None):
        status = await get_provider_status()
    assert status["configured"] is False
    assert status["healthy"] is False
    assert status["provider"] is None


async def test_provider_status_configured_healthy():
    """Returns configured=True and healthy=True when provider is reachable."""
    mock_provider = AsyncMock()
    mock_provider.provider_name = "openai"
    mock_provider.health_check = AsyncMock(return_value=True)

    with patch("app.services.ai_service.get_provider", return_value=mock_provider):
        with patch("app.core.config.settings") as mock_settings:
            mock_settings.LLM_MODEL = "gpt-4o-mini"
            status = await get_provider_status()

    assert status["configured"] is True
    assert status["healthy"] is True
    assert status["provider"] == "openai"


async def test_provider_status_configured_unhealthy():
    """Returns healthy=False when provider is configured but unreachable."""
    mock_provider = AsyncMock()
    mock_provider.provider_name = "ollama"
    mock_provider.health_check = AsyncMock(return_value=False)

    with patch("app.services.ai_service.get_provider", return_value=mock_provider):
        with patch("app.core.config.settings") as mock_settings:
            mock_settings.LLM_MODEL = "codellama"
            status = await get_provider_status()

    assert status["configured"] is True
    assert status["healthy"] is False


# ── factory ────────────────────────────────────────────────────────────────────

async def test_factory_returns_none_when_provider_empty():
    """Factory returns None when LLM_PROVIDER is empty."""
    from app.llm.factory import get_provider
    with patch("app.llm.factory.settings") as mock_settings:
        mock_settings.LLM_PROVIDER = ""
        result = get_provider()
    assert result is None


async def test_factory_raises_on_unknown_provider():
    """Factory raises ProviderError for unknown provider names."""
    from app.llm.factory import get_provider
    from app.llm.base import ProviderError
    with patch("app.llm.factory.settings") as mock_settings:
        mock_settings.LLM_PROVIDER = "notareal_llm"
        with pytest.raises(ProviderError):
            get_provider()


# ── api endpoint ──────────────────────────────────────────────────────────────

async def test_ai_status_endpoint_no_provider(client):
    """GET /code/ai-status returns configured=False when no provider set."""
    with patch("app.services.ai_service.get_provider", return_value=None):
        resp = await client.get("/code/ai-status")
    assert resp.status_code == 200
    data = resp.json()
    assert data["configured"] is False


async def test_ai_explain_endpoint_requires_auth(client):
    """POST /code/ai-explain requires authentication."""
    resp = await client.post(
        "/code/ai-explain",
        json={"code": "x = 5", "language": "python", "ai_mode": True},
    )
    assert resp.status_code == 401
