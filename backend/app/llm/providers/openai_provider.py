"""
OpenAI provider (GPT-4o, GPT-4o-mini, etc.)

Also compatible with any OpenAI-compatible API via OPENAI_BASE_URL override.
This includes: Azure OpenAI, LM Studio, LocalAI, vLLM.

Configuration (in .env):
    LLM_PROVIDER=openai
    OPENAI_API_KEY=sk-...
    LLM_MODEL=gpt-4o-mini        # or gpt-4o, gpt-3.5-turbo
    OPENAI_BASE_URL=              # optional, leave empty for default OpenAI
"""

from __future__ import annotations

import httpx

from app.llm.base import BaseLLMProvider, ProviderError
from app.llm.prompt_templates import build_explanation_prompt
from app.core.config import settings


class OpenAIProvider(BaseLLMProvider):

    provider_name = "openai"

    def __init__(self) -> None:
        if not settings.OPENAI_API_KEY:
            raise ProviderError(
                "OPENAI_API_KEY is not set in environment.",
                provider_name=self.provider_name,
            )
        self._api_key = settings.OPENAI_API_KEY
        self._model = settings.LLM_MODEL or "gpt-4o-mini"
        self._base_url = (settings.OPENAI_BASE_URL or "https://api.openai.com").rstrip("/")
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
                    f"{self._base_url}/v1/chat/completions",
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
                    raise ProviderError("OpenAI returned empty content.", provider_name=self.provider_name)
                return content
        except httpx.HTTPStatusError as exc:
            raise ProviderError(
                f"OpenAI API error {exc.response.status_code}: {exc.response.text[:200]}",
                provider_name=self.provider_name,
                original=exc,
            ) from exc
        except httpx.TimeoutException as exc:
            raise ProviderError(
                f"OpenAI request timed out after {self._timeout}s.",
                provider_name=self.provider_name,
                original=exc,
            ) from exc
        except Exception as exc:
            raise ProviderError(
                f"OpenAI unexpected error: {exc}",
                provider_name=self.provider_name,
                original=exc,
            ) from exc

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.post(
                    f"{self._base_url}/v1/chat/completions",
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
