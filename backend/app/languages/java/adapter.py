"""
Java language adapter.

Uses javalang to parse and interpret Java source code via an AST simulator.
No JDK is required.

Scope: single public class named 'Main' with a main() method.
"""

from __future__ import annotations

import javalang

from app.languages.base import BaseLanguageAdapter
from app.languages.java.complexity import analyze_complexity
from app.languages.java.simulator import simulate as _simulate
from app.schemas.code import ValidationResult

_DEFAULT_CODE = """\
// Java example - edit and click Visualize
// Your class must be named 'Main'
public class Main {
    public static void main(String[] args) {
        int[] numbers = {64, 34, 25, 12, 22, 11, 90};
        bubbleSort(numbers);
        for (int n : numbers) {
            System.out.print(n + " ");
        }
        System.out.println();
    }

    static void bubbleSort(int[] arr) {
        int n = arr.length;
        for (int i = 0; i < n - 1; i++) {
            for (int j = 0; j < n - i - 1; j++) {
                if (arr[j] > arr[j + 1]) {
                    int temp = arr[j];
                    arr[j] = arr[j + 1];
                    arr[j + 1] = temp;
                }
            }
        }
    }
}
"""


class JavaAdapter(BaseLanguageAdapter):

    language_id = "java"
    display_name = "Java 17"
    monaco_language = "java"
    default_code = _DEFAULT_CODE

    def validate(self, source: str) -> ValidationResult:
        """
        Parse the source with javalang to validate syntax.
        Returns clean error messages with line information when available.
        """
        try:
            javalang.parse.parse(source)
            return ValidationResult(valid=True)
        except javalang.parser.JavaSyntaxError as exc:
            line = exc.at.position.line if exc.at and exc.at.position else None
            return ValidationResult(valid=False, error=exc.description, line=line)
        except javalang.tokenizer.LexerError as exc:
            position = getattr(exc, "position", None)
            line = position.line if position else None
            return ValidationResult(valid=False, error=str(exc), line=line)
        except Exception as exc:
            return ValidationResult(valid=False, error=f"Validation failed: {exc}", line=None)

    def estimate_complexity(self, source: str) -> str:
        return analyze_complexity(source)

    def simulate(self, source: str) -> list[dict]:
        return _simulate(source)

    async def simulate_stream(self, source, breakpoints, on_step, get_input, wait_resume):
        steps = self.simulate(source)
        for step in steps:
            line = step.get("line", 0)
            if line in breakpoints:
                await wait_resume(line)
            await on_step(step)

    def supports_input(self) -> bool:
        return False

    def supports_breakpoints(self) -> bool:
        return True
