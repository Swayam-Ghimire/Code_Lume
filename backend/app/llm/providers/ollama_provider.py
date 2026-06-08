"""
Ollama provider — local LLM inference, no API key required.

Ollama runs models locally via a REST API at http://localhost:11434.
Install Ollama from https://ollama.com, then run:
    ollama pull codellama   (or llama3, mistral, etc.)

Configuration (in .env):
    LLM_PROVIDER=ollama
    LLM_MODEL=codellama          # or llama3, mistral, deepseek-coder
    OLLAMA_BASE_URL=http://localhost:11434   # default
    # No API key required
"""

from __future__ import annotations

import httpx

from app.llm.base import BaseLLMProvider, ProviderError
from app.llm.prompt_templates import build_explanation_prompt
from app.core.config import settings


class OllamaProvider(BaseLLMProvider):

    provider_name = "ollama"

    def __init__(self) -> None:
        self._base_url = (settings.OLLAMA_BASE_URL or "http://localhost:11434").rstrip("/")
        self._model = settings.LLM_MODEL or "codellama"
        # Ollama can be slow for first inference — use a longer timeout
        self._timeout = max(settings.LLM_TIMEOUT_SECONDS, 120)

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
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": settings.LLM_TEMPERATURE,
                "num_predict": 1024,
            },
        }
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    f"{self._base_url}/api/generate",
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                content = data.get("response", "").strip()
                if not content:
                    raise ProviderError("Ollama returned empty response.", provider_name=self.provider_name)
                return content
        except httpx.HTTPStatusError as exc:
            raise ProviderError(
                f"Ollama API error {exc.response.status_code}: {exc.response.text[:200]}",
                provider_name=self.provider_name,
                original=exc,
            ) from exc
        except httpx.ConnectError as exc:
            raise ProviderError(
                f"Cannot connect to Ollama at {self._base_url}. "
                f"Is Ollama running? Try: ollama serve",
                provider_name=self.provider_name,
                original=exc,
            ) from exc
        except httpx.TimeoutException as exc:
            raise ProviderError(
                f"Ollama request timed out after {self._timeout}s. "
                f"Model '{self._model}' may be loading — try again in a moment.",
                provider_name=self.provider_name,
                original=exc,
            ) from exc
        except Exception as exc:
            raise ProviderError(
                f"Ollama unexpected error: {exc}",
                provider_name=self.provider_name,
                original=exc,
            ) from exc

    async def health_check(self) -> bool:
        """Check Ollama is running and the configured model is available."""
        try:
            async with httpx.AsyncClient(timeout=3) as client:
                # /api/tags returns list of available models
                response = await client.get(f"{self._base_url}/api/tags")
                if response.status_code != 200:
                    return False
                models = response.json().get("models", [])
                model_names = [m.get("name", "").split(":")[0] for m in models]
                configured_model = self._model.split(":")[0]
                return configured_model in model_names
        except Exception:
            return False
