"""
xAI provider (Grok models).

xAI's API is OpenAI-compatible. This provider reuses the same HTTP structure
but points to xAI's base URL and uses xAI API keys.

Configuration (in .env):
    LLM_PROVIDER=xai
    XAI_API_KEY=xai-...
    LLM_MODEL=grok-3-mini-fast   # or grok-3, grok-2
"""

from __future__ import annotations

import httpx

from app.llm.base import BaseLLMProvider, ProviderError
from app.llm.prompt_templates import build_explanation_prompt
from app.core.config import settings

_XAI_BASE_URL = "https://api.x.ai/v1"


class XAIProvider(BaseLLMProvider):

    provider_name = "xai"

    def __init__(self) -> None:
        if not settings.XAI_API_KEY:
            raise ProviderError(
                "XAI_API_KEY is not set in environment.",
                provider_name=self.provider_name,
            )
        self._api_key = settings.XAI_API_KEY
        self._model = settings.LLM_MODEL or "grok-3-mini-fast"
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
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 1024,
            "temperature": settings.LLM_TEMPERATURE,
        }
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    f"{_XAI_BASE_URL}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self._api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"]["content"].strip()
                if not content:
                    raise ProviderError("xAI returned empty content.", provider_name=self.provider_name)
                return content
        except httpx.HTTPStatusError as exc:
            raise ProviderError(
                f"xAI API error {exc.response.status_code}: {exc.response.text[:200]}",
                provider_name=self.provider_name,
                original=exc,
            ) from exc
        except httpx.TimeoutException as exc:
            raise ProviderError(
                f"xAI request timed out after {self._timeout}s.",
                provider_name=self.provider_name,
                original=exc,
            ) from exc
        except Exception as exc:
            raise ProviderError(
                f"xAI unexpected error: {exc}",
                provider_name=self.provider_name,
                original=exc,
            ) from exc

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.post(
                    f"{_XAI_BASE_URL}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self._api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self._model,
                        "messages": [{"role": "user", "content": "Hi"}],
                        "max_tokens": 1,
                    },
                )
                return response.status_code == 200
        except Exception:
            return False
