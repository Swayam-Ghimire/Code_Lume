"""Groq provider — ultra-fast LLM inference via Groq Cloud."""

from __future__ import annotations

import httpx

from app.llm.base import BaseLLMProvider, ProviderError
from app.llm.prompt_templates import build_explanation_prompt
from app.core.config import settings

_GROQ_BASE_URL = "https://api.groq.com/openai/v1"


class GroqProvider(BaseLLMProvider):

    provider_name = "groq"

    def __init__(self) -> None:
        if not settings.GROQ_API_KEY:
            raise ProviderError(
                "GROQ_API_KEY is not set in environment. "
                "Get a free key at https://console.groq.com",
                provider_name=self.provider_name,
            )
        self._api_key = settings.GROQ_API_KEY
        self._model = settings.LLM_MODEL or "llama-3.3-70b-versatile"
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
                    f"{_GROQ_BASE_URL}/chat/completions",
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
                    raise ProviderError(
                        "Groq returned empty content.",
                        provider_name=self.provider_name,
                    )
                return content
        except httpx.HTTPStatusError as exc:
            raise ProviderError(
                f"Groq API error {exc.response.status_code}: {exc.response.text[:200]}",
                provider_name=self.provider_name,
                original=exc,
            ) from exc
        except httpx.TimeoutException as exc:
            raise ProviderError(
                f"Groq request timed out after {self._timeout}s.",
                provider_name=self.provider_name,
                original=exc,
            ) from exc
        except Exception as exc:
            raise ProviderError(
                f"Groq unexpected error: {exc}",
                provider_name=self.provider_name,
                original=exc,
            ) from exc

    async def health_check(self) -> bool:
        """Check Groq is reachable and the API key is valid."""
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(
                    f"{_GROQ_BASE_URL}/models",
                    headers={
                        "Authorization": f"Bearer {self._api_key}",
                    },
                )
                return response.status_code == 200
        except Exception:
            return False
