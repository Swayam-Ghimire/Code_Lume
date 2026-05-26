"""
Java AST explainer.

Provides short, user-friendly explanations for simulator steps.
"""

from __future__ import annotations

from typing import Iterable


def explain_declaration(pairs: Iterable[tuple[str, object]]) -> str:
    parts = [f"{name} = {value!r}" for name, value in pairs]
    joined = ", ".join(parts) if parts else "variables"
    return f"Declared {joined}"


def explain_assignment(target: str, value: object) -> str:
    return f"Assigned {target} = {value!r}"


def explain_if(result: bool) -> str:
    return f"Condition evaluated to {result}"


def explain_loop(loop_kind: str, iteration: int | None = None) -> str:
    if iteration is None:
        return f"Starting {loop_kind} loop"
    return f"{loop_kind.capitalize()} loop iteration {iteration}"


def explain_call(name: str) -> str:
    return f"Calling {name}()"


def explain_print(output: str) -> str:
    return f"Printing: {output}"


def explain_return(value: object) -> str:
    return f"Returning {value!r}"
