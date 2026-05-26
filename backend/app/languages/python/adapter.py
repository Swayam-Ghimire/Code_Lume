"""
Python language adapter.

Wraps the existing AST-based simulator, explainer, and complexity analyzer.
Supports interactive input() and breakpoints via simulate_stream().
"""

from __future__ import annotations

from app.languages.base import BaseLanguageAdapter
from app.schemas.code import ValidationResult

from app.languages.python.simulator import simulate as _simulate
from app.languages.python.simulator import simulate_stream as _simulate_stream
from app.languages.python.complexity import analyze_complexity


_DEFAULT_CODE = """\
# Python example - edit and click Visualize
numbers = [3, 1, 4, 1, 5, 9, 2, 6]
total = 0
for n in numbers:
    total += n
average = total / len(numbers)
print(f"Sum: {total}, Average: {average}")
"""


class PythonAdapter(BaseLanguageAdapter):

    language_id = "python"
    display_name = "Python 3"
    monaco_language = "python"
    default_code = _DEFAULT_CODE

    def validate(self, source: str) -> ValidationResult:
        import ast
        try:
            ast.parse(source)
            return ValidationResult(valid=True)
        except SyntaxError as e:
            return ValidationResult(
                valid=False,
                error=e.msg,
                line=e.lineno,
                col=e.offset,
            )

    def estimate_complexity(self, source: str) -> str:
        return analyze_complexity(source)

    def simulate(self, source: str) -> list[dict]:
        return _simulate(source)

    async def simulate_stream(self, source, breakpoints, on_step, get_input, wait_resume):
        await _simulate_stream(source, breakpoints, on_step, get_input, wait_resume)

    def supports_input(self) -> bool:
        return True

    def supports_breakpoints(self) -> bool:
        return True
