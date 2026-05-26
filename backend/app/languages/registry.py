"""
Language registry.

All registered adapters are available to the API layer via get_adapter().
To add a new language: import its adapter, call _register(), done.
"""

from __future__ import annotations

from app.languages.base import BaseLanguageAdapter


# ── Internal registry ────────────────────────────────────────

_REGISTRY: dict[str, BaseLanguageAdapter] = {}


def _register(adapter: BaseLanguageAdapter) -> None:
    """Register an adapter. Called at module load time."""
    if adapter.language_id in _REGISTRY:
        raise ValueError(
            f"Language '{adapter.language_id}' is already registered. "
            "Each language_id must be unique."
        )
    _REGISTRY[adapter.language_id] = adapter


# ── Register all supported languages here ────────────────────
# Order determines display order in the frontend dropdown.

from app.languages.python.adapter import PythonAdapter
from app.languages.java.adapter import JavaAdapter

_register(PythonAdapter())
_register(JavaAdapter())


# ── Public API ───────────────────────────────────────────────

def get_adapter(language_id: str) -> BaseLanguageAdapter:
    """
    Return the adapter for the given language_id.
    Raises HTTP-compatible ValueError if the language is not registered.
    """
    adapter = _REGISTRY.get(language_id)
    if adapter is None:
        supported = sorted(_REGISTRY.keys())
        raise ValueError(
            f"Unsupported language '{language_id}'. "
            f"Supported languages: {supported}"
        )
    return adapter


def list_languages() -> list[dict]:
    """
    Return metadata for all registered languages.
    Used by GET /languages to populate the frontend dropdown.
    """
    return [adapter.to_dict() for adapter in _REGISTRY.values()]


def is_supported(language_id: str) -> bool:
    """Return True if the language is registered."""
    return language_id in _REGISTRY
