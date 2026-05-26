"""
Rule-based natural-language explainer.

Produces a human-readable explanation string for each AST node type
that the simulator encounters.

Supports:
    - Assignments (simple and augmented)
    - Function calls and method calls
    - For / While loops
    - If / elif / else conditionals
    - Function definitions
    - Class definitions
    - Return statements
    - Comprehensions (list, set, dict)
    - Attribute assignments (self.x = ...)
    - Instance method dispatch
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
    if isinstance(node, ast.ClassDef):
        return _explain_class_def(node, **ctx)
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


# ────────────────────────── assignments ──────────────────────────


def _explain_assign(node: ast.Assign, variables: dict) -> str:
    targets = ", ".join(_expr_to_str(t) for t in node.targets)
    value_src = _expr_to_str(node.value)

    # Check if target is an attribute assignment (self.x = ...)
    for t in node.targets:
        if isinstance(t, ast.Attribute):
            obj_name = _expr_to_str(t.value)
            attr_name = t.attr
            return _explain_attr_assign(obj_name, attr_name, value_src, variables)

    # Regular assignment — try to show evaluated result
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


def _explain_attr_assign(obj_name: str, attr_name: str, value_src: str, variables: dict) -> str:
    """Explain self.attr = value assignments."""
    return f"Setting {obj_name}.{attr_name} = {value_src}"


# ────────────────────────── function / method calls ──────────────────────────


def _explain_call(node: ast.Call, variables: dict) -> str:
    func_name = _expr_to_str(node.func)

    # print() calls
    if func_name == "print":
        args = ", ".join(_expr_to_str(a) for a in node.args)
        return f"Printing: {args}"

    # Method calls: obj.method(args)
    if isinstance(node.func, ast.Attribute):
        return _explain_method_call(node, variables)

    # Regular function calls
    args = ", ".join(_expr_to_str(a) for a in node.args)
    return f"Calling function {func_name}({args})"


def _explain_method_call(node: ast.Call, variables: dict) -> str:
    """Explain obj.method(args) calls."""
    attr_node = node.func
    assert isinstance(attr_node, ast.Attribute)

    obj_src = _expr_to_str(attr_node.value)
    method_name = attr_node.attr
    args = ", ".join(_expr_to_str(a) for a in node.args)

    # Check if the object is a known variable and show its type
    obj_val = variables.get(obj_src)

    # Mutating methods get a special description
    mutating_methods = {
        "append", "pop", "insert", "remove", "sort", "reverse",
        "extend", "clear", "update", "add", "discard",
    }

    if method_name in mutating_methods and obj_val is not None:
        return _explain_mutating_method(obj_src, method_name, args, obj_val)

    if obj_val is not None:
        type_name = type(obj_val).__name__
        return f"Calling {type_name} method .{method_name}({args}) on '{obj_src}'"

    return f"Calling .{method_name}({args}) on {obj_src}"


def _explain_mutating_method(var_name: str, method: str, args: str, obj_val: Any) -> str:
    """Explain mutating method calls — show the updated state."""
    return f"{var_name}.{method}({args}) → {var_name} is now {obj_val!r}"


# ────────────────────────── loops ──────────────────────────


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


# ────────────────────────── conditionals ──────────────────────────


def _explain_if(node: ast.If, variables: dict, **ctx) -> str:
    test_src = _expr_to_str(node.test)
    branch = ctx.get("branch", True)
    return f"Condition '{test_src}' evaluated to {branch}"


# ────────────────────────── function definitions ──────────────────────────


def _explain_function_def(node: ast.FunctionDef) -> str:
    args = ", ".join(a.arg for a in node.args.args)
    return f"Defining function '{node.name}({args})'"


# ────────────────────────── class definitions ──────────────────────────


def _explain_class_def(node: ast.ClassDef, **ctx) -> str:
    """Explain a class definition — list its methods."""
    method_names = ctx.get("method_names", [])
    if method_names:
        methods_str = ", ".join(method_names)
        return f"Defining class '{node.name}' with methods: {methods_str}"
    return f"Defining class '{node.name}'"


# ────────────────────────── return ──────────────────────────


def _explain_return(node: ast.Return, variables: dict) -> str:
    if node.value is None:
        return "Returning None"
    val_src = _expr_to_str(node.value)
    return f"Returning {val_src}"


# ────────────────────────── comprehensions ──────────────────────────


def _explain_list_comp(iter_src: str, count: int) -> str:
    """Explain a list comprehension result."""
    return f"Building a list of {count} items using a list comprehension over {iter_src}"


def _explain_set_comp(iter_src: str, count: int) -> str:
    """Explain a set comprehension result."""
    return f"Building a set of {count} unique items from a set comprehension over {iter_src}"


def _explain_dict_comp(iter_src: str, count: int) -> str:
    """Explain a dict comprehension result."""
    return f"Building a dict of {count} key-value pairs from a dict comprehension over {iter_src}"


# ────────────────────────── instance-related ──────────────────────────


def _explain_instantiation(class_name: str) -> str:
    """Explain a class instantiation."""
    return f"Creating a new {class_name} instance — running __init__"


def _explain_method_dispatch(class_name: str, method_name: str) -> str:
    """Explain an instance method call dispatch."""
    return f"Calling instance method {method_name}() on {class_name} instance"
