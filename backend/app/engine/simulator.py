"""
AST-based step-by-step Python code simulator.

Walks through parsed AST nodes, maintains a variable state dictionary,
and captures a snapshot (step) at each meaningful line of execution.

Supported constructs:
    - Variable assignments (simple & augmented)
    - Arithmetic / string operations
    - print() calls
    - for / while loops (bounded iteration)
    - if / elif / else
    - Simple function definitions & calls
    - return statements

Unsupported constructs raise a graceful UnsupportedConstructError.
"""

from __future__ import annotations

import ast
import copy
import operator
from typing import Any

from app.engine.explainer import explain_node

# ────────────────────── constants ──────────────────────

MAX_LOOP_ITERATIONS = 200   # safety cap
MAX_TOTAL_STEPS = 1000      # prevent runaway traces

# ────────────────────── exceptions ──────────────────────


class SimulationError(Exception):
    """Base class for simulator errors."""


class UnsupportedConstructError(SimulationError):
    """Raised when the code uses a construct we don't support."""


class RuntimeSimulationError(SimulationError):
    """Raised for simulated runtime errors (e.g. division by zero)."""


# ────────────────────── public API ──────────────────────


def simulate(source: str) -> list[dict]:
    """
    Parse and simulate the given Python source code.

    Returns a list of step dicts:
        {
            "line": int,
            "code": str,
            "variables": dict,
            "explanation": str,
            "output": str | None,
        }
    """
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return [{
            "line": exc.lineno or 1,
            "code": "",
            "variables": {},
            "explanation": f"Syntax error: {exc.msg}",
            "output": None,
        }]

    source_lines = source.splitlines()
    ctx = _SimContext(source_lines)

    try:
        _exec_body(tree.body, ctx)
    except UnsupportedConstructError as exc:
        ctx.steps.append({
            "line": 0,
            "code": "",
            "variables": copy.deepcopy(ctx.variables),
            "explanation": f"⚠️ Unsupported: {exc}",
            "output": None,
        })
    except RuntimeSimulationError as exc:
        ctx.steps.append({
            "line": 0,
            "code": "",
            "variables": copy.deepcopy(ctx.variables),
            "explanation": f"❌ Runtime error: {exc}",
            "output": None,
        })

    return ctx.steps


# ────────────────────── simulation context ──────────────────────


class _SimContext:
    """Mutable simulation state."""

    def __init__(self, source_lines: list[str]):
        self.source_lines = source_lines
        self.variables: dict[str, Any] = {}
        self.functions: dict[str, ast.FunctionDef] = {}
        self.steps: list[dict] = []
        self.total_steps = 0

    def snapshot(self, node: ast.AST, explanation: str, output: str | None = None):
        self.total_steps += 1
        if self.total_steps > MAX_TOTAL_STEPS:
            raise RuntimeSimulationError("Execution exceeded maximum steps — possible infinite loop.")
        lineno = getattr(node, "lineno", 0)
        code = self.source_lines[lineno - 1] if 0 < lineno <= len(self.source_lines) else ""
        self.steps.append({
            "line": lineno,
            "code": code.rstrip(),
            "variables": copy.deepcopy(self.variables),
            "explanation": explanation,
            "output": output,
        })


# ────────────────────── execution helpers ──────────────────────

def _exec_body(body: list[ast.stmt], ctx: _SimContext):
    for node in body:
        _exec_node(node, ctx)


def _exec_node(node: ast.stmt, ctx: _SimContext):
    """Dispatch a single statement node."""

    # ── assignments ──
    if isinstance(node, ast.Assign):
        _exec_assign(node, ctx)

    elif isinstance(node, ast.AugAssign):
        _exec_aug_assign(node, ctx)

    # ── expression statements (print, function calls) ──
    elif isinstance(node, ast.Expr):
        _exec_expr(node, ctx)

    # ── for loop ──
    elif isinstance(node, ast.For):
        _exec_for(node, ctx)

    # ── while loop ──
    elif isinstance(node, ast.While):
        _exec_while(node, ctx)

    # ── if / elif / else ──
    elif isinstance(node, ast.If):
        _exec_if(node, ctx)

    # ── function definition ──
    elif isinstance(node, ast.FunctionDef):
        _exec_function_def(node, ctx)

    # ── return ──
    elif isinstance(node, ast.Return):
        _exec_return(node, ctx)

    # ── pass ──
    elif isinstance(node, ast.Pass):
        pass  # nothing to do

    # ── import (ignore gracefully) ──
    elif isinstance(node, (ast.Import, ast.ImportFrom)):
        pass

    else:
        raise UnsupportedConstructError(
            f"'{type(node).__name__}' statements are not supported. "
            "CodeLume supports variable assignments, arithmetic, print, loops, "
            "conditionals, and simple function definitions."
        )


# ───────── assignments ─────────

def _exec_assign(node: ast.Assign, ctx: _SimContext):
    value = _eval_expr(node.value, ctx)
    for target in node.targets:
        _assign_target(target, value, ctx)
    explanation = explain_node(node, ctx.variables)
    ctx.snapshot(node, explanation)


def _exec_aug_assign(node: ast.AugAssign, ctx: _SimContext):
    target_name = _target_name(node.target)
    if target_name not in ctx.variables:
        raise RuntimeSimulationError(f"Variable '{target_name}' used before assignment.")
    current = ctx.variables[target_name]
    rhs = _eval_expr(node.value, ctx)
    result = _apply_binop(node.op, current, rhs)
    ctx.variables[target_name] = result
    explanation = explain_node(node, ctx.variables)
    ctx.snapshot(node, explanation)


def _assign_target(target: ast.AST, value: Any, ctx: _SimContext):
    if isinstance(target, ast.Name):
        ctx.variables[target.id] = value
    elif isinstance(target, ast.Tuple) and isinstance(value, (tuple, list)):
        for t, v in zip(target.elts, value):
            _assign_target(t, v, ctx)
    else:
        raise UnsupportedConstructError("Only simple variable and tuple-unpacking assignments are supported.")


# ───────── expressions ─────────

def _exec_expr(node: ast.Expr, ctx: _SimContext):
    if isinstance(node.value, ast.Call):
        result = _eval_call(node.value, ctx)
        if _is_print_call(node.value):
            output_str = result if isinstance(result, str) else str(result)
            explanation = explain_node(node, ctx.variables)
            ctx.snapshot(node, explanation, output=output_str)
        else:
            explanation = explain_node(node, ctx.variables)
            ctx.snapshot(node, explanation)
    else:
        _eval_expr(node.value, ctx)


# ───────── loops ─────────

def _exec_for(node: ast.For, ctx: _SimContext):
    iterable = _eval_expr(node.iter, ctx)
    try:
        iterable = list(iterable)
    except TypeError:
        raise RuntimeSimulationError(f"Cannot iterate over {type(iterable).__name__}")

    if len(iterable) > MAX_LOOP_ITERATIONS:
        iterable = iterable[:MAX_LOOP_ITERATIONS]

    target_name = _target_name(node.target)

    for i, val in enumerate(iterable):
        ctx.variables[target_name] = val
        explanation = explain_node(node, ctx.variables, iteration=i + 1)
        ctx.snapshot(node, explanation)
        _exec_body(node.body, ctx)


def _exec_while(node: ast.While, ctx: _SimContext):
    iteration = 0
    while _eval_expr(node.test, ctx):
        iteration += 1
        if iteration > MAX_LOOP_ITERATIONS:
            raise RuntimeSimulationError("While loop exceeded maximum iterations.")
        explanation = explain_node(node, ctx.variables, iteration=iteration)
        ctx.snapshot(node, explanation)
        _exec_body(node.body, ctx)


# ───────── conditionals ─────────

def _exec_if(node: ast.If, ctx: _SimContext):
    test_result = _eval_expr(node.test, ctx)
    explanation = explain_node(node, ctx.variables, branch=bool(test_result))
    ctx.snapshot(node, explanation)
    if test_result:
        _exec_body(node.body, ctx)
    else:
        _exec_body(node.orelse, ctx)


# ───────── functions ─────────

def _exec_function_def(node: ast.FunctionDef, ctx: _SimContext):
    ctx.functions[node.name] = node
    explanation = explain_node(node, ctx.variables)
    ctx.snapshot(node, explanation)


def _exec_return(node: ast.Return, ctx: _SimContext):
    explanation = explain_node(node, ctx.variables)
    ctx.snapshot(node, explanation)
    raise _ReturnSignal(_eval_expr(node.value, ctx) if node.value else None)


class _ReturnSignal(Exception):
    """Internal signal to unwind the call stack on return."""
    def __init__(self, value: Any):
        self.value = value


# ────────────────────── expression evaluator ──────────────────────

def _eval_expr(node: ast.expr, ctx: _SimContext) -> Any:
    """Evaluate an AST expression node and return its Python value."""

    if isinstance(node, ast.Constant):
        return node.value

    if isinstance(node, ast.Name):
        if node.id in ctx.variables:
            return ctx.variables[node.id]
        # Built-in names
        builtins_map = {"True": True, "False": False, "None": None}
        if node.id in builtins_map:
            return builtins_map[node.id]
        raise RuntimeSimulationError(f"Variable '{node.id}' is not defined.")

    if isinstance(node, ast.BinOp):
        left = _eval_expr(node.left, ctx)
        right = _eval_expr(node.right, ctx)
        return _apply_binop(node.op, left, right)

    if isinstance(node, ast.UnaryOp):
        operand = _eval_expr(node.operand, ctx)
        return _apply_unaryop(node.op, operand)

    if isinstance(node, ast.BoolOp):
        return _eval_boolop(node, ctx)

    if isinstance(node, ast.Compare):
        return _eval_compare(node, ctx)

    if isinstance(node, ast.Call):
        return _eval_call(node, ctx)

    if isinstance(node, ast.List):
        return [_eval_expr(e, ctx) for e in node.elts]

    if isinstance(node, ast.Tuple):
        return tuple(_eval_expr(e, ctx) for e in node.elts)

    if isinstance(node, ast.Dict):
        keys = [_eval_expr(k, ctx) if k else None for k in node.keys]
        values = [_eval_expr(v, ctx) for v in node.values]
        return dict(zip(keys, values))

    if isinstance(node, ast.Subscript):
        obj = _eval_expr(node.value, ctx)
        sl = _eval_expr(node.slice, ctx)
        try:
            return obj[sl]
        except (IndexError, KeyError, TypeError) as e:
            raise RuntimeSimulationError(str(e))

    if isinstance(node, ast.Attribute):
        obj = _eval_expr(node.value, ctx)
        try:
            return getattr(obj, node.attr)
        except AttributeError:
            raise RuntimeSimulationError(f"'{type(obj).__name__}' has no attribute '{node.attr}'")

    if isinstance(node, ast.IfExp):
        test = _eval_expr(node.test, ctx)
        return _eval_expr(node.body, ctx) if test else _eval_expr(node.orelse, ctx)

    if isinstance(node, ast.JoinedStr):  # f-strings
        parts = []
        for v in node.values:
            if isinstance(v, ast.Constant):
                parts.append(str(v.value))
            elif isinstance(v, ast.FormattedValue):
                parts.append(str(_eval_expr(v.value, ctx)))
            else:
                parts.append(str(_eval_expr(v, ctx)))
        return "".join(parts)

    raise UnsupportedConstructError(
        f"Expression type '{type(node).__name__}' is not supported."
    )


# ───────── function calls ─────────

def _eval_call(node: ast.Call, ctx: _SimContext) -> Any:
    func_name = _expr_name(node.func)

    # Built-in functions
    if func_name == "print":
        args = [_eval_expr(a, ctx) for a in node.args]
        return " ".join(str(a) for a in args)

    if func_name == "range":
        args = [_eval_expr(a, ctx) for a in node.args]
        return range(*args)

    if func_name == "len":
        args = [_eval_expr(a, ctx) for a in node.args]
        if len(args) != 1:
            raise RuntimeSimulationError("len() takes exactly one argument")
        return len(args[0])

    if func_name == "int":
        args = [_eval_expr(a, ctx) for a in node.args]
        return int(args[0]) if args else 0

    if func_name == "float":
        args = [_eval_expr(a, ctx) for a in node.args]
        return float(args[0]) if args else 0.0

    if func_name == "str":
        args = [_eval_expr(a, ctx) for a in node.args]
        return str(args[0]) if args else ""

    if func_name == "abs":
        args = [_eval_expr(a, ctx) for a in node.args]
        return abs(args[0])

    if func_name == "max":
        args = [_eval_expr(a, ctx) for a in node.args]
        return max(*args) if len(args) > 1 else max(args[0])

    if func_name == "min":
        args = [_eval_expr(a, ctx) for a in node.args]
        return min(*args) if len(args) > 1 else min(args[0])

    if func_name == "type":
        args = [_eval_expr(a, ctx) for a in node.args]
        return type(args[0]).__name__

    if func_name == "input":
        return ""  # Simulate empty input

    # User-defined functions
    if func_name in ctx.functions:
        return _call_user_function(func_name, node.args, ctx)

    raise UnsupportedConstructError(
        f"Function '{func_name}()' is not supported. "
        "Supported: print, range, len, int, float, str, abs, max, min, "
        "and simple user-defined functions."
    )


def _call_user_function(name: str, call_args: list[ast.expr], ctx: _SimContext) -> Any:
    """Execute a user-defined function with simple variable scoping."""
    func_node = ctx.functions[name]
    param_names = [a.arg for a in func_node.args.args]
    arg_values = [_eval_expr(a, ctx) for a in call_args]

    if len(param_names) != len(arg_values):
        raise RuntimeSimulationError(
            f"Function '{name}' expects {len(param_names)} argument(s), got {len(arg_values)}."
        )

    # Save current variables and set up local scope
    saved_vars = copy.deepcopy(ctx.variables)
    for pname, pval in zip(param_names, arg_values):
        ctx.variables[pname] = pval

    result = None
    try:
        _exec_body(func_node.body, ctx)
    except _ReturnSignal as ret:
        result = ret.value

    # Restore outer scope
    ctx.variables = saved_vars
    return result


# ───────── operators ─────────

_BINOP_MAP = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_CMPOP_MAP = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
    ast.In: lambda a, b: a in b,
    ast.NotIn: lambda a, b: a not in b,
}


def _apply_binop(op: ast.operator, left: Any, right: Any) -> Any:
    func = _BINOP_MAP.get(type(op))
    if func is None:
        raise UnsupportedConstructError(f"Operator '{type(op).__name__}' is not supported.")
    try:
        return func(left, right)
    except ZeroDivisionError:
        raise RuntimeSimulationError("Division by zero.")
    except TypeError as e:
        raise RuntimeSimulationError(str(e))


def _apply_unaryop(op: ast.unaryop, operand: Any) -> Any:
    if isinstance(op, ast.USub):
        return -operand
    if isinstance(op, ast.UAdd):
        return +operand
    if isinstance(op, ast.Not):
        return not operand
    raise UnsupportedConstructError(f"Unary operator '{type(op).__name__}' is not supported.")


def _eval_boolop(node: ast.BoolOp, ctx: _SimContext) -> Any:
    if isinstance(node.op, ast.And):
        result = True
        for val_node in node.values:
            result = _eval_expr(val_node, ctx)
            if not result:
                return result
        return result
    else:  # Or
        result = False
        for val_node in node.values:
            result = _eval_expr(val_node, ctx)
            if result:
                return result
        return result


def _eval_compare(node: ast.Compare, ctx: _SimContext) -> bool:
    left = _eval_expr(node.left, ctx)
    for op, comparator in zip(node.ops, node.comparators):
        right = _eval_expr(comparator, ctx)
        func = _CMPOP_MAP.get(type(op))
        if func is None:
            raise UnsupportedConstructError(f"Comparison '{type(op).__name__}' is not supported.")
        if not func(left, right):
            return False
        left = right
    return True


# ───────── utilities ─────────

def _is_print_call(node: ast.Call) -> bool:
    return _expr_name(node.func) == "print"


def _expr_name(node: ast.expr) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return f"{_expr_name(node.value)}.{node.attr}"
    return "?"


def _target_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    raise UnsupportedConstructError("Only simple variable names are supported as assignment targets.")
