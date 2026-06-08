"""
BaseLLMProvider — abstract interface for all LLM providers.

Every provider in app/llm/providers/ must inherit this class and implement
both abstract methods. The factory returns an instance of the correct subclass
based on the LLM_PROVIDER environment variable.

Design rules:
  - Providers must never raise exceptions to callers.
    Catch all provider-specific errors internally and raise ProviderError.
  - generate_explanation() must always return a non-empty string or raise ProviderError.
  - health_check() must never raise — return False on any failure.
  - Providers must respect LLM_TIMEOUT_SECONDS from settings.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class ProviderError(Exception):
    """
    Raised by a provider when the LLM call fails for any reason.
    Callers (ai_service.py) catch this and handle graceful degradation.

    Attributes:
        provider_name: which provider raised this (e.g. "openai")
        original:      the underlying exception, if available
    """

    def __init__(self, message: str, provider_name: str = "", original: Exception | None = None):
        super().__init__(message)
        self.provider_name = provider_name
        self.original = original


class BaseLLMProvider(ABC):
    """Abstract base class for all LLM provider implementations."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """
        Lowercase identifier for this provider.
        Must match the value used in LLM_PROVIDER env var.
        Examples: "openai", "anthropic", "xai", "ollama"
        """
        ...

    @abstractmethod
    async def generate_explanation(
        self,
        code: str,
        trace: list[dict],
        complexity: str,
        language: str,
        prompt_override: str | None = None,
    ) -> str:
        """
        Generate a plain-English educational explanation of the code.

        Parameters:
            code:       full source code submitted by the user
            trace:      execution steps from the simulator, each dict has:
                        {type, line, code, variables, explanation, output}
            complexity: Big-O string e.g. "O(n)", "O(n^2)"
            language:   language identifier e.g. "python", "java"
            prompt_override: optional full prompt to send instead of the
                             default analysis-summary prompt.

        Returns:
            Non-empty string containing the AI explanation.
            Must never return an empty string.

        Raises:
            ProviderError: on any failure (network, auth, timeout, etc.)
        """
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """
        Check whether the provider is reachable and correctly configured.

        Returns True if a minimal test call succeeds.
        Returns False on any failure — never raises.

        Used by GET /code/ai-status to tell the frontend if AI is available.
        Keep the test call as cheap as possible (smallest model, 1 token).
        """
        ...
