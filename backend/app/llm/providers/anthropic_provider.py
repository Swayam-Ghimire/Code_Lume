"""
Anthropic provider (Claude models).

Uses Anthropic's Messages API directly via httpx.
Does NOT use the anthropic Python SDK to avoid adding a heavy dependency.

Configuration (in .env):
    LLM_PROVIDER=anthropic
    ANTHROPIC_API_KEY=sk-ant-...
    LLM_MODEL=claude-haiku-4-5-20251001   # cheapest/fastest Claude
                                           # or claude-sonnet-4-6
"""

from __future__ import annotations

import httpx

from app.llm.base import BaseLLMProvider, ProviderError
from app.llm.prompt_templates import build_explanation_prompt
from app.core.config import settings

_ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
_ANTHROPIC_VERSION = "2023-06-01"


class AnthropicProvider(BaseLLMProvider):

    provider_name = "anthropic"

    def __init__(self) -> None:
        if not settings.ANTHROPIC_API_KEY:
            raise ProviderError(
                "ANTHROPIC_API_KEY is not set in environment.",
                provider_name=self.provider_name,
            )
        self._api_key = settings.ANTHROPIC_API_KEY
        self._model = settings.LLM_MODEL or "claude-haiku-4-5-20251001"
        self._timeout = settings.LLM_TIMEOUT_SECONDS

    async def generate_explanation(
        self,
        code: str,
        trace: list[dict],
        complexity: str,
        language: str,
        prompt_override: str | None = None,
    ) -> str:
        prompt = prompt_override or build_explanation_prompt(code, trace, complexity, language)
        payload = {
            "model": self._model,
            "max_tokens": 1024,
            "messages": [{"role": "user", "content": prompt}],
        }
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    _ANTHROPIC_API_URL,
                    headers={
                        "x-api-key": self._api_key,
                        "anthropic-version": _ANTHROPIC_VERSION,
                        "content-type": "application/json",
                    },
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                # Anthropic returns: {"content": [{"type": "text", "text": "..."}]}
                content_blocks = data.get("content", [])
                text = " ".join(
                    block["text"]
                    for block in content_blocks
                    if block.get("type") == "text"
                ).strip()
                if not text:
                    raise ProviderError("Anthropic returned empty content.", provider_name=self.provider_name)
                return text
        except httpx.HTTPStatusError as exc:
            raise ProviderError(
                f"Anthropic API error {exc.response.status_code}: {exc.response.text[:200]}",
                provider_name=self.provider_name,
                original=exc,
            ) from exc
        except httpx.TimeoutException as exc:
            raise ProviderError(
                f"Anthropic request timed out after {self._timeout}s.",
                provider_name=self.provider_name,
                original=exc,
            ) from exc
        except Exception as exc:
            raise ProviderError(
                f"Anthropic unexpected error: {exc}",
                provider_name=self.provider_name,
                original=exc,
            ) from exc

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.post(
                    _ANTHROPIC_API_URL,
                    headers={
                        "x-api-key": self._api_key,
                        "anthropic-version": _ANTHROPIC_VERSION,
                        "content-type": "application/json",
                    },
                    json={
                        "model": self._model,
                        "max_tokens": 1,
                        "messages": [{"role": "user", "content": "Hi"}],
                    },
                )
                return response.status_code == 200
        except Exception:
            return False
