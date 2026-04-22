"""
Rule-based natural-language explainer.

Produces a human-readable explanation string for each AST node type
that the simulator encounters.
"""

from __future__ import annotations

import ast
from typing import Any


def explain_node(node: ast.AST, variables: dict[str, Any], **ctx) -> str:
    """Return a plain-English explanation for a given AST node."""
    if isinstance(node, ast.Assign):
        return _explain_assign(node, variables)
    if isinstance(node, ast.AugAssign):
        return _explain_aug_assign(node, variables)
    if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
        return _explain_call(node.value, variables)
    if isinstance(node, ast.For):
        return _explain_for(node, variables, **ctx)
    if isinstance(node, ast.While):
        return _explain_while(node, variables, **ctx)
    if isinstance(node, ast.If):
        return _explain_if(node, variables, **ctx)
    if isinstance(node, ast.FunctionDef):
        return _explain_function_def(node)
    if isinstance(node, ast.Return):
        return _explain_return(node, variables)
    return f"Executing line {getattr(node, 'lineno', '?')}"


# ────────────────────────── helpers ──────────────────────────

def _expr_to_str(node: ast.expr) -> str:
    """Best-effort conversion of an AST expression node to source text."""
    try:
        return ast.unparse(node)
    except Exception:
        return "?"


def _explain_assign(node: ast.Assign, variables: dict) -> str:
    targets = ", ".join(_expr_to_str(t) for t in node.targets)
    value_src = _expr_to_str(node.value)
    # Try to show the evaluated result
    target_names = [_expr_to_str(t) for t in node.targets]
    results = []
    for name in target_names:
        if name in variables:
            results.append(f"{name} = {variables[name]!r}")
    if results:
        return f"Variable {', '.join(results)} (from expression: {value_src})"
    return f"Assigning {value_src} to {targets}"


def _explain_aug_assign(node: ast.AugAssign, variables: dict) -> str:
    target = _expr_to_str(node.target)
    op_map = {
        ast.Add: "+=", ast.Sub: "-=", ast.Mult: "*=",
        ast.Div: "/=", ast.FloorDiv: "//=", ast.Mod: "%=",
        ast.Pow: "**=",
    }
    op_str = op_map.get(type(node.op), "?=")
    value_src = _expr_to_str(node.value)
    if target in variables:
        return f"Variable '{target}' updated with {op_str} {value_src} → now {variables[target]!r}"
    return f"'{target}' {op_str} {value_src}"


def _explain_call(node: ast.Call, variables: dict) -> str:
    func_name = _expr_to_str(node.func)
    if func_name == "print":
        args = ", ".join(_expr_to_str(a) for a in node.args)
        return f"Printing: {args}"
    args = ", ".join(_expr_to_str(a) for a in node.args)
    return f"Calling function {func_name}({args})"


def _explain_for(node: ast.For, variables: dict, **ctx) -> str:
    target = _expr_to_str(node.target)
    iter_src = _expr_to_str(node.iter)
    iteration = ctx.get("iteration")
    if iteration is not None:
        val = variables.get(target, "?")
        return f"Loop iteration {iteration}: '{target}' = {val!r} (iterating over {iter_src})"
    return f"Starting for loop: for {target} in {iter_src}"


def _explain_while(node: ast.While, variables: dict, **ctx) -> str:
    test_src = _expr_to_str(node.test)
    iteration = ctx.get("iteration")
    if iteration is not None:
        return f"While loop iteration {iteration}: condition '{test_src}' is True"
    return f"Starting while loop with condition: {test_src}"


def _explain_if(node: ast.If, variables: dict, **ctx) -> str:
    test_src = _expr_to_str(node.test)
    branch = ctx.get("branch", True)
    return f"Condition '{test_src}' evaluated to {branch}"


def _explain_function_def(node: ast.FunctionDef) -> str:
    args = ", ".join(a.arg for a in node.args.args)
    return f"Defining function '{node.name}({args})'"


def _explain_return(node: ast.Return, variables: dict) -> str:
    if node.value is None:
        return "Returning None"
    val_src = _expr_to_str(node.value)
    return f"Returning {val_src}"
