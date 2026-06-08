"""
LLM Provider Factory.

Reads LLM_PROVIDER from the environment and returns the configured provider.
Returns None if LLM_PROVIDER is not set — AI features are disabled when None.

Usage:
    from app.llm.factory import get_provider
    provider = get_provider()
    if provider is None:
        return "AI not configured"
    explanation = await provider.generate_explanation(...)

Design rules:
  - get_provider() is called once per request — it is not cached.
    This allows hot-reloading of provider config without restart.
    If performance becomes a concern, cache it with an @lru_cache.
  - Import errors from missing config raise ProviderError immediately.
    This surfaces misconfiguration at request time, not at startup.
"""

from __future__ import annotations

from app.llm.base import BaseLLMProvider
from app.core.config import settings


def get_provider() -> BaseLLMProvider | None:
    """
    Return the configured LLM provider based on LLM_PROVIDER env var.

    Returns None if LLM_PROVIDER is empty or not set.
    Raises ProviderError if LLM_PROVIDER is set but misconfigured
    (e.g. missing API key).
    """
    provider_name = (settings.LLM_PROVIDER or "").strip().lower()

    if not provider_name:
        return None

    if provider_name == "openai":
        from app.llm.providers.openai_provider import OpenAIProvider
        return OpenAIProvider()

    if provider_name == "anthropic":
        from app.llm.providers.anthropic_provider import AnthropicProvider
        return AnthropicProvider()

    if provider_name == "xai":
        from app.llm.providers.xai_provider import XAIProvider
        return XAIProvider()

    if provider_name == "ollama":
        from app.llm.providers.ollama_provider import OllamaProvider
        return OllamaProvider()

    if provider_name == "groq":
        from app.llm.providers.groq_provider import GroqProvider
        return GroqProvider()

    from app.llm.base import ProviderError
    raise ProviderError(
        f"Unknown LLM_PROVIDER value: '{provider_name}'. "
        f"Supported values: openai, anthropic, xai, ollama, groq",
        provider_name=provider_name,
    )
