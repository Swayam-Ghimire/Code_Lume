"""
BaseLanguageAdapter - the interface every language plugin must implement.

Adding a new language to CodeLume means:
  1. Create backend/app/languages/<lang>/adapter.py
  2. Define a class that inherits BaseLanguageAdapter
  3. Implement all abstract methods
  4. Register it in backend/app/languages/registry.py

Nothing else needs to change.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Awaitable, Callable

from app.schemas.code import ValidationResult


class BaseLanguageAdapter(ABC):
    """
    Abstract base class for all language execution adapters.

    Each adapter is responsible for:
      - Syntax validation
      - Step-by-step execution trace generation
      - Big-O complexity estimation
      - Streaming execution (for WebSocket mode)

    All adapters must produce steps that conform to the shared
    trace schema defined below. The frontend ExecutionPlayback
    component renders this schema - adapters must not deviate from it.
    """

    # ── Identity ──────────────────────────────────────────────

    @property
    @abstractmethod
    def language_id(self) -> str:
        """
        Unique lowercase identifier used in API payloads and database records.
        Examples: 'python', 'java'
        Must be URL-safe (no spaces, no special characters).
        """
        ...

    @property
    @abstractmethod
    def display_name(self) -> str:
        """
        Human-readable name shown in the frontend language selector.
        Examples: 'Python 3', 'Java 17'
        """
        ...

    @property
    @abstractmethod
    def monaco_language(self) -> str:
        """
        Monaco Editor language identifier for syntax highlighting.
        Must match a valid Monaco language ID.
        Examples: 'python', 'java'
        See: https://github.com/microsoft/monaco-editor/tree/main/src/basic-languages
        """
        ...

    @property
    def default_code(self) -> str:
        """
        A short starter code snippet shown in the editor when this language
        is first selected. Override in each adapter.
        """
        return ""

    # ── Core Operations ───────────────────────────────────────

    @abstractmethod
    def validate(self, source: str) -> ValidationResult:
        """
        Check whether the source code is syntactically valid.

        Returns ValidationResult(valid=True) on success.
        Returns ValidationResult(valid=False, error=..., line=..., col=...)
        on failure.

        Must be fast - this is called on every keystroke (debounced).
        Must not execute the code.
        """
        ...

    @abstractmethod
    def estimate_complexity(self, source: str) -> str:
        """
        Estimate the Big-O time complexity of the source code.

        Returns a string such as 'O(1)', 'O(n)', 'O(n^2)', 'O(n log n)'.
        Returns 'O(?)' if complexity cannot be determined or source is invalid.

        This is a best-effort static analysis - not a formal proof.
        """
        ...

    @abstractmethod
    def simulate(self, source: str) -> list[dict]:
        """
        Execute the source code and return a complete execution trace.

        Used by the HTTP POST /code/analyze endpoint (non-streaming path).

        Every dict in the returned list must conform to the shared step schema:
            {
                "type":        "STEP",         # always this string
                "line":        int,            # 1-indexed line number
                "code":        str,            # source text of this line (stripped)
                "variables":   dict,           # JSON-safe snapshot of all variables
                "explanation": str,            # plain-English description of this step
                "output":      str | None,     # captured stdout for this step, or None
            }

        On error, return a list with a single error step:
            {
                "type":        "STEP",
                "line":        0,
                "code":        "",
                "variables":   {},
                "explanation": "❌ Error message here",
                "output":      None,
            }

        Never raise an exception from this method - catch all errors internally
        and return them as error steps.
        """
        ...

    @abstractmethod
    async def simulate_stream(
        self,
        source: str,
        breakpoints: set[int],
        on_step: Callable[[dict], Awaitable[None]],
        get_input: Callable[[str], Awaitable[str]],
        wait_resume: Callable[[int], Awaitable[None]],
    ) -> None:
        """
        Stream execution step by step. Used by the WebSocket /ws/analyze endpoint.

        Parameters:
            source:       source code to execute
            breakpoints:  set of line numbers where execution should pause
            on_step:      async callback - call with each step dict as execution advances
            get_input:    async callback - call when the code requests user input.
                          Pass the prompt string, receive the user's response string.
                          Example: name = await get_input("Enter your name: ")
            wait_resume:  async callback - call when a breakpoint line is hit.
                          Pass the line number. Returns when the user clicks Resume.
                          Example: await wait_resume(line_number)

        The step dicts passed to on_step must use the same schema as simulate().

        Breakpoint check: before calling on_step for a step, check whether
        step["line"] is in breakpoints. If so, call wait_resume(step["line"])
        first, then call on_step.

        This method should not return until execution is fully complete or
        an unrecoverable error occurs. Never raise - emit error steps instead.
        """
        ...

    # ── Optional Hooks ────────────────────────────────────────

    def supports_input(self) -> bool:
        """
        Return True if this adapter supports interactive input() / stdin.
        Used by the frontend to show/hide the InputModal feature hint.
        Default: False. Override to True in adapters that implement get_input.
        """
        return False

    def supports_breakpoints(self) -> bool:
        """
        Return True if this adapter supports breakpoint pausing.
        Default: False. Override to True in adapters that implement wait_resume.
        """
        return False

    # ── Registry Metadata ─────────────────────────────────────

    def to_dict(self) -> dict:
        """
        Serialize adapter metadata for the GET /languages API response.
        The frontend uses this to build the language selector dropdown.
        """
        return {
            "id": self.language_id,
            "name": self.display_name,
            "monaco_language": self.monaco_language,
            "default_code": self.default_code,
            "supports_input": self.supports_input(),
            "supports_breakpoints": self.supports_breakpoints(),
        }
