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
    - Comprehensions (list, set, dict, generator)
    - Built-in methods on list, dict, str
    - Basic class definitions and instantiation (OOP)

Unsupported constructs raise a graceful UnsupportedConstructError.
"""

from __future__ import annotations

import ast
import asyncio
import copy
import operator
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable

from app.engine.explainer import explain_node

# ────────────────────── constants ──────────────────────

MAX_LOOP_ITERATIONS = 200   # safety cap
MAX_TOTAL_STEPS = 1000      # prevent runaway traces
MAX_STRING_LENGTH = 1000    # characters — truncate long strings in snapshots
MAX_COLLECTION_SIZE = 500   # items — cap lists/sets/dicts in snapshots

# ────────────────────── OOP instance representation ──────────────────────


class _SimObject:
    """Lightweight representation of a user-defined class instance."""

    def __init__(self, class_name: str):
        self.class_name = class_name
        self.attrs: dict[str, Any] = {}

    def __repr__(self) -> str:
        items = ", ".join(f"{k}={v!r}" for k, v in self.attrs.items())
        return f"{self.class_name}({items})"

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
            "type": "STEP",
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
            "type": "STEP",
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
            "type": "STEP",
            "line": 0,
            "code": "",
            "variables": _make_json_safe(ctx.variables),
            "explanation": f"⚠️ Unsupported: {exc}",
            "output": None,
        })
    except RuntimeSimulationError as exc:
        ctx.steps.append({
            "type": "STEP",
            "line": 0,
            "code": "",
            "variables": _make_json_safe(ctx.variables),
            "explanation": f"❌ Runtime error: {exc}",
            "output": None,
        })

    return ctx.steps


# ────────────────────── simulation context ──────────────────────


class _SimContext:
    """Mutable simulation state."""

    def __init__(
        self,
        source_lines: list[str],
        *,
        input_fn: Callable[[str], str] | None = None,
        step_callback: Callable[[dict], None] | None = None,
        resume_fn: Callable[[int], None] | None = None,
        breakpoints: set[int] | None = None,
        cancelled: threading.Event | None = None,
    ):
        self.source_lines = source_lines
        self.variables: dict[str, Any] = {}
        self.functions: dict[str, ast.FunctionDef] = {}
        self.classes: dict[str, ast.ClassDef] = {}
        self.steps: list[dict] = []
        self.total_steps = 0
        # Phase 8: callbacks for interactive execution
        self.input_fn: Callable[[str], str] = input_fn or (lambda prompt: "")
        self.step_callback: Callable[[dict], None] | None = step_callback
        self.resume_fn: Callable[[int], None] = resume_fn or (lambda line: None)
        self.breakpoints: set[int] = breakpoints or set()
        self.cancelled: threading.Event = cancelled or threading.Event()

    def snapshot(self, node: ast.AST, explanation: str, output: str | None = None):
        # Check for cancellation (WebSocket disconnected)
        if self.cancelled.is_set():
            raise RuntimeSimulationError("Execution cancelled.")

        self.total_steps += 1
        if self.total_steps > MAX_TOTAL_STEPS:
            raise RuntimeSimulationError("Execution exceeded maximum steps — possible infinite loop.")
        lineno = getattr(node, "lineno", 0)
        code = self.source_lines[lineno - 1] if 0 < lineno <= len(self.source_lines) else ""
        step = {
            "type": "STEP",
            "line": lineno,
            "code": code.rstrip(),
            "variables": _make_json_safe(self.variables),
            "explanation": explanation,
            "output": output,
        }

        # In streaming mode, push to callback instead of appending
        if self.step_callback is not None:
            self.step_callback(step)
        else:
            self.steps.append(step)

        # Check for breakpoints
        if lineno in self.breakpoints:
            self.resume_fn(lineno)


# ────────────────────── JSON-safe serialization ──────────────────────


def _make_json_safe(value: Any) -> Any:
    """
    Recursively convert a value into a JSON-compatible form.

    This is a pure function — it does NOT mutate its input.
    Called on the variables dict before every snapshot to ensure
    SQLAlchemy JSON columns and Pydantic responses can serialize it.

    Rules:
        - int, float, str, bool, None → returned as-is (with length guards)
        - set   → sorted list (sort by str() for mixed types)
        - tuple → list
        - _SimObject → structured dict with __type, class, attrs
        - dict  → recursively applied, keys coerced to str
        - list  → recursively applied
        - anything else → str(value)
    """
    # ── primitives ──
    if value is None or isinstance(value, (bool, int, float)):
        return value

    if isinstance(value, str):
        if len(value) > MAX_STRING_LENGTH:
            return value[:MAX_STRING_LENGTH] + "...[truncated]"
        return value

    # ── _SimObject → structured dict ──
    if isinstance(value, _SimObject):
        return {
            "__type": "object",
            "class": value.class_name,
            "attrs": {str(k): _make_json_safe(v) for k, v in value.attrs.items()},
        }

    # ── set → sorted list ──

    if isinstance(value, set):
        try:
            items = sorted(value)
        except TypeError:
            items = sorted(value, key=str)
        safe = [_make_json_safe(i) for i in items]
        if len(safe) > MAX_COLLECTION_SIZE:
            safe = safe[:MAX_COLLECTION_SIZE]
            safe.append(f"...[{len(value) - MAX_COLLECTION_SIZE} more items]")
        return safe

    if isinstance(value, tuple):
        items = [_make_json_safe(i) for i in value]
        if len(items) > MAX_COLLECTION_SIZE:
            items = items[:MAX_COLLECTION_SIZE]
            items.append(f"...[{len(value) - MAX_COLLECTION_SIZE} more items]")
        return items

    if isinstance(value, list):
        items = [_make_json_safe(i) for i in value]
        if len(items) > MAX_COLLECTION_SIZE:
            items = items[:MAX_COLLECTION_SIZE]
            items.append(f"...[{len(value) - MAX_COLLECTION_SIZE} more items]")
        return items

    if isinstance(value, dict):
        result = {}
        count = 0
        for dk, dv in value.items():
            if count >= MAX_COLLECTION_SIZE:
                result[f"...[{len(value) - MAX_COLLECTION_SIZE} more keys]"] = "..."
                break
            result[str(dk)] = _make_json_safe(dv)
            count += 1
        return result

    return str(value)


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

    # ── class definition ──
    elif isinstance(node, ast.ClassDef):
        _exec_class_def(node, ctx)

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
            "conditionals, function definitions, class definitions, and comprehensions."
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
    elif isinstance(target, ast.Attribute):
        # Support self.attr = value (OOP)
        obj = _eval_expr(target.value, ctx)
        if isinstance(obj, _SimObject):
            obj.attrs[target.attr] = value
        else:
            raise UnsupportedConstructError(
                "Attribute assignment is only supported on class instances (self.attr = value)."
            )
    elif isinstance(target, ast.Subscript):
        # Support list[index] = value and dict[key] = value
        obj = _eval_expr(target.value, ctx)
        key = _eval_expr(target.slice, ctx)
        try:
            obj[key] = value
        except (IndexError, KeyError, TypeError) as e:
            raise RuntimeSimulationError(str(e))
    else:
        raise UnsupportedConstructError(
            "Only simple variable, tuple-unpacking, attribute, and subscript assignments are supported."
        )


# ───────── expressions ─────────

def _exec_expr(node: ast.Expr, ctx: _SimContext):
    if isinstance(node.value, ast.Call):
        result = _eval_call(node.value, ctx)
        if _is_print_call(node.value):
            output_str = result if isinstance(result, str) else str(result)
            explanation = explain_node(node, ctx.variables)
            ctx.snapshot(node, explanation, output=output_str)
        elif _is_method_call(node.value):
            # Mutating method calls produce a snapshot with updated state
            explanation = explain_node(node, ctx.variables)
            ctx.snapshot(node, explanation)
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


# ───────── classes (OOP) ─────────

def _exec_class_def(node: ast.ClassDef, ctx: _SimContext):
    """Store a class definition and register any methods defined inside it."""
    ctx.classes[node.name] = node
    method_names = [
        item.name for item in node.body
        if isinstance(item, ast.FunctionDef)
    ]
    explanation = explain_node(node, ctx.variables, method_names=method_names)
    ctx.snapshot(node, explanation)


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

    if isinstance(node, ast.Set):
        return {_eval_expr(e, ctx) for e in node.elts}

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
        # Handle _SimObject attribute access
        if isinstance(obj, _SimObject):
            if node.attr in obj.attrs:
                return obj.attrs[node.attr]
            raise RuntimeSimulationError(
                f"'{obj.class_name}' instance has no attribute '{node.attr}'"
            )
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

    # ── comprehensions ──
    if isinstance(node, ast.ListComp):
        return _eval_list_comp(node, ctx)

    if isinstance(node, ast.SetComp):
        return _eval_set_comp(node, ctx)

    if isinstance(node, ast.DictComp):
        return _eval_dict_comp(node, ctx)

    if isinstance(node, ast.GeneratorExp):
        # Evaluate generator expressions eagerly as a list for simulation purposes
        return _eval_generator_exp(node, ctx)

    if isinstance(node, ast.Slice):
        lower = _eval_expr(node.lower, ctx) if node.lower else None
        upper = _eval_expr(node.upper, ctx) if node.upper else None
        step = _eval_expr(node.step, ctx) if node.step else None
        return slice(lower, upper, step)

    if isinstance(node, ast.Starred):
        return _eval_expr(node.value, ctx)

    raise UnsupportedConstructError(
        f"Expression type '{type(node).__name__}' is not supported."
    )


# ───────── comprehensions ─────────

def _eval_comprehension_loop(
    generators: list[ast.comprehension],
    gen_idx: int,
    ctx: _SimContext,
    body_fn,
    iteration_count: list[int],
):
    """
    Recursively iterate through comprehension generators.
    Calls body_fn() for each valid combination of loop variables.
    """
    if gen_idx >= len(generators):
        body_fn()
        return

    gen = generators[gen_idx]
    iterable = _eval_expr(gen.iter, ctx)
    try:
        iterable = list(iterable)
    except TypeError:
        raise RuntimeSimulationError(f"Cannot iterate over {type(iterable).__name__}")

    target_name = _target_name(gen.target)

    for val in iterable:
        iteration_count[0] += 1
        if iteration_count[0] > MAX_LOOP_ITERATIONS:
            raise RuntimeSimulationError("Comprehension exceeded maximum iterations.")

        ctx.variables[target_name] = val

        # Check all if-conditions (filters)
        all_pass = True
        for if_clause in gen.ifs:
            if not _eval_expr(if_clause, ctx):
                all_pass = False
                break

        if all_pass:
            _eval_comprehension_loop(generators, gen_idx + 1, ctx, body_fn, iteration_count)


def _eval_list_comp(node: ast.ListComp, ctx: _SimContext) -> list:
    """Evaluate a list comprehension: [expr for x in iter if cond]."""
    result: list[Any] = []
    saved_vars = copy.deepcopy(ctx.variables)
    iteration_count = [0]

    def body():
        result.append(_eval_expr(node.elt, ctx))

    _eval_comprehension_loop(node.generators, 0, ctx, body, iteration_count)

    # Restore variables (comprehension variables are local)
    ctx.variables = saved_vars
    return result


def _eval_set_comp(node: ast.SetComp, ctx: _SimContext) -> set:
    """Evaluate a set comprehension: {expr for x in iter if cond}."""
    result: set[Any] = set()
    saved_vars = copy.deepcopy(ctx.variables)
    iteration_count = [0]

    def body():
        result.add(_eval_expr(node.elt, ctx))

    _eval_comprehension_loop(node.generators, 0, ctx, body, iteration_count)
    ctx.variables = saved_vars
    return result


def _eval_dict_comp(node: ast.DictComp, ctx: _SimContext) -> dict:
    """Evaluate a dict comprehension: {key: val for x in iter if cond}."""
    result: dict[Any, Any] = {}
    saved_vars = copy.deepcopy(ctx.variables)
    iteration_count = [0]

    def body():
        k = _eval_expr(node.key, ctx)
        v = _eval_expr(node.value, ctx)
        result[k] = v

    _eval_comprehension_loop(node.generators, 0, ctx, body, iteration_count)
    ctx.variables = saved_vars
    return result


def _eval_generator_exp(node: ast.GeneratorExp, ctx: _SimContext) -> list:
    """Evaluate a generator expression eagerly (treated as a list for simulation)."""
    result: list[Any] = []
    saved_vars = copy.deepcopy(ctx.variables)
    iteration_count = [0]

    def body():
        result.append(_eval_expr(node.elt, ctx))

    _eval_comprehension_loop(node.generators, 0, ctx, body, iteration_count)
    ctx.variables = saved_vars
    return result


# ───────── function calls ─────────

def _eval_call(node: ast.Call, ctx: _SimContext) -> Any:
    """Evaluate a function or method call."""

    # ── Method calls: obj.method(args) ──
    if isinstance(node.func, ast.Attribute):
        return _eval_method_call(node, ctx)

    func_name = _expr_name(node.func)

    # ── Built-in functions ──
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
        if isinstance(args[0], _SimObject):
            return args[0].class_name
        return type(args[0]).__name__

    if func_name == "input":
        prompt_arg = _eval_expr(node.args[0], ctx) if node.args else ""
        return ctx.input_fn(str(prompt_arg))

    if func_name == "sorted":
        args = [_eval_expr(a, ctx) for a in node.args]
        reverse = False
        for kw in node.keywords:
            if kw.arg == "reverse":
                reverse = _eval_expr(kw.value, ctx)
        return sorted(args[0], reverse=reverse)

    if func_name == "enumerate":
        args = [_eval_expr(a, ctx) for a in node.args]
        start = 0
        if len(args) > 1:
            start = args[1]
        return list(enumerate(args[0], start=start))

    if func_name == "zip":
        args = [_eval_expr(a, ctx) for a in node.args]
        return list(zip(*args))

    if func_name == "sum":
        args = [_eval_expr(a, ctx) for a in node.args]
        if len(args) == 2:
            return sum(args[0], args[1])
        return sum(args[0])

    if func_name == "round":
        args = [_eval_expr(a, ctx) for a in node.args]
        if len(args) == 2:
            return round(args[0], args[1])
        return round(args[0])

    if func_name == "list":
        args = [_eval_expr(a, ctx) for a in node.args]
        return list(args[0]) if args else []

    if func_name == "dict":
        args = [_eval_expr(a, ctx) for a in node.args]
        if args:
            return dict(args[0])
        # Handle keyword arguments: dict(a=1, b=2)
        if node.keywords:
            return {kw.arg: _eval_expr(kw.value, ctx) for kw in node.keywords}
        return {}

    if func_name == "set":
        args = [_eval_expr(a, ctx) for a in node.args]
        return set(args[0]) if args else set()

    if func_name == "tuple":
        args = [_eval_expr(a, ctx) for a in node.args]
        return tuple(args[0]) if args else ()

    if func_name == "isinstance":
        args = [_eval_expr(a, ctx) for a in node.args]
        obj = args[0]
        type_name = args[1] if isinstance(args[1], str) else str(args[1])
        # For _SimObject, check against class name
        if isinstance(obj, _SimObject):
            return obj.class_name == type_name
        # For Python built-ins, check type name
        return type(obj).__name__ == type_name

    if func_name == "bool":
        args = [_eval_expr(a, ctx) for a in node.args]
        return bool(args[0]) if args else False

    if func_name == "repr":
        args = [_eval_expr(a, ctx) for a in node.args]
        return repr(args[0])

    # ── Class instantiation ──
    if func_name in ctx.classes:
        return _instantiate_class(func_name, node.args, node.keywords, ctx)

    # ── User-defined functions ──
    if func_name in ctx.functions:
        return _call_user_function(func_name, node.args, ctx)

    raise UnsupportedConstructError(
        f"Function '{func_name}()' is not supported. "
        "Supported: print, range, len, int, float, str, abs, max, min, "
        "sorted, enumerate, zip, sum, round, list, dict, set, tuple, isinstance, "
        "and simple user-defined functions/classes."
    )


# ───────── method calls ─────────

# Supported methods by type
_LIST_METHODS = {
    "append", "pop", "insert", "remove", "sort", "reverse",
    "extend", "copy", "count", "index", "clear",
}
_DICT_METHODS = {
    "get", "keys", "values", "items", "update", "pop",
    "setdefault", "copy", "clear",
}
_STR_METHODS = {
    "split", "join", "strip", "lstrip", "rstrip",
    "upper", "lower", "replace", "startswith", "endswith",
    "find", "count", "format", "title", "capitalize",
    "isdigit", "isalpha", "isalnum", "isupper", "islower",
}
_SET_METHODS = {
    "add", "remove", "discard", "pop", "clear",
    "union", "intersection", "difference", "copy",
}


def _eval_method_call(node: ast.Call, ctx: _SimContext) -> Any:
    """Evaluate obj.method(args) calls."""
    attr_node = node.func
    assert isinstance(attr_node, ast.Attribute)

    obj = _eval_expr(attr_node.value, ctx)
    method_name = attr_node.attr
    args = [_eval_expr(a, ctx) for a in node.args]

    # ── _SimObject instance method calls ──
    if isinstance(obj, _SimObject):
        return _call_instance_method(obj, method_name, args, ctx)

    # ── List methods ──
    if isinstance(obj, list):
        return _eval_list_method(obj, method_name, args, ctx)

    # ── Dict methods ──
    if isinstance(obj, dict):
        return _eval_dict_method(obj, method_name, args, ctx)

    # ── String methods ──
    if isinstance(obj, str):
        return _eval_str_method(obj, method_name, args)

    # ── Set methods ──
    if isinstance(obj, set):
        return _eval_set_method(obj, method_name, args)

    raise UnsupportedConstructError(
        f"Method calls on '{type(obj).__name__}' objects are not supported."
    )


def _eval_list_method(obj: list, method: str, args: list, ctx: _SimContext) -> Any:
    """Handle list method calls."""
    if method not in _LIST_METHODS:
        raise UnsupportedConstructError(
            f"List method '.{method}()' is not supported. "
            f"Supported: {', '.join(sorted(_LIST_METHODS))}"
        )

    if method == "append":
        obj.append(args[0])
        return None
    if method == "pop":
        return obj.pop(args[0] if args else -1)
    if method == "insert":
        obj.insert(args[0], args[1])
        return None
    if method == "remove":
        obj.remove(args[0])
        return None
    if method == "sort":
        obj.sort()
        return None
    if method == "reverse":
        obj.reverse()
        return None
    if method == "extend":
        obj.extend(args[0])
        return None
    if method == "copy":
        return obj.copy()
    if method == "count":
        return obj.count(args[0])
    if method == "index":
        return obj.index(args[0])
    if method == "clear":
        obj.clear()
        return None


def _eval_dict_method(obj: dict, method: str, args: list, ctx: _SimContext) -> Any:
    """Handle dict method calls."""
    if method not in _DICT_METHODS:
        raise UnsupportedConstructError(
            f"Dict method '.{method}()' is not supported. "
            f"Supported: {', '.join(sorted(_DICT_METHODS))}"
        )

    if method == "get":
        default = args[1] if len(args) > 1 else None
        return obj.get(args[0], default)
    if method == "keys":
        return list(obj.keys())
    if method == "values":
        return list(obj.values())
    if method == "items":
        return list(obj.items())
    if method == "update":
        obj.update(args[0])
        return None
    if method == "pop":
        default = args[1] if len(args) > 1 else None
        return obj.pop(args[0], default)
    if method == "setdefault":
        default = args[1] if len(args) > 1 else None
        return obj.setdefault(args[0], default)
    if method == "copy":
        return obj.copy()
    if method == "clear":
        obj.clear()
        return None


def _eval_str_method(obj: str, method: str, args: list) -> Any:
    """Handle string method calls."""
    if method not in _STR_METHODS:
        raise UnsupportedConstructError(
            f"String method '.{method}()' is not supported. "
            f"Supported: {', '.join(sorted(_STR_METHODS))}"
        )

    if method == "split":
        return obj.split(args[0] if args else None)
    if method == "join":
        return obj.join(args[0])
    if method == "strip":
        return obj.strip(args[0] if args else None)
    if method == "lstrip":
        return obj.lstrip(args[0] if args else None)
    if method == "rstrip":
        return obj.rstrip(args[0] if args else None)
    if method == "upper":
        return obj.upper()
    if method == "lower":
        return obj.lower()
    if method == "replace":
        return obj.replace(args[0], args[1])
    if method == "startswith":
        return obj.startswith(args[0])
    if method == "endswith":
        return obj.endswith(args[0])
    if method == "find":
        return obj.find(args[0])
    if method == "count":
        return obj.count(args[0])
    if method == "format":
        return obj.format(*args)
    if method == "title":
        return obj.title()
    if method == "capitalize":
        return obj.capitalize()
    if method == "isdigit":
        return obj.isdigit()
    if method == "isalpha":
        return obj.isalpha()
    if method == "isalnum":
        return obj.isalnum()
    if method == "isupper":
        return obj.isupper()
    if method == "islower":
        return obj.islower()


def _eval_set_method(obj: set, method: str, args: list) -> Any:
    """Handle set method calls."""
    if method not in _SET_METHODS:
        raise UnsupportedConstructError(
            f"Set method '.{method}()' is not supported. "
            f"Supported: {', '.join(sorted(_SET_METHODS))}"
        )

    if method == "add":
        obj.add(args[0])
        return None
    if method == "remove":
        obj.remove(args[0])
        return None
    if method == "discard":
        obj.discard(args[0])
        return None
    if method == "pop":
        return obj.pop()
    if method == "clear":
        obj.clear()
        return None
    if method == "union":
        return obj.union(args[0])
    if method == "intersection":
        return obj.intersection(args[0])
    if method == "difference":
        return obj.difference(args[0])
    if method == "copy":
        return obj.copy()


# ───────── OOP: class instantiation & instance methods ─────────

def _instantiate_class(class_name: str, call_args: list[ast.expr],
                       keywords: list[ast.keyword], ctx: _SimContext) -> _SimObject:
    """Create an instance of a user-defined class and run __init__."""
    class_node = ctx.classes[class_name]
    instance = _SimObject(class_name)

    # Find __init__ method
    init_method = None
    for item in class_node.body:
        if isinstance(item, ast.FunctionDef) and item.name == "__init__":
            init_method = item
            break

    if init_method is None:
        # No __init__, return empty instance
        return instance

    # Prepare arguments: skip 'self' parameter
    param_names = [a.arg for a in init_method.args.args]
    if param_names and param_names[0] == "self":
        param_names = param_names[1:]

    arg_values = [_eval_expr(a, ctx) for a in call_args]

    if len(param_names) != len(arg_values):
        raise RuntimeSimulationError(
            f"__init__ of '{class_name}' expects {len(param_names)} argument(s), "
            f"got {len(arg_values)}."
        )

    # Save current variables and set up local scope for __init__
    saved_vars = copy.deepcopy(ctx.variables)
    ctx.variables["self"] = instance
    for pname, pval in zip(param_names, arg_values):
        ctx.variables[pname] = pval

    try:
        _exec_body(init_method.body, ctx)
    except _ReturnSignal:
        pass  # __init__ returning is fine

    # Restore outer scope
    ctx.variables = saved_vars
    return instance


def _call_instance_method(obj: _SimObject, method_name: str,
                          args: list, ctx: _SimContext) -> Any:
    """Call a method on a _SimObject instance."""
    class_name = obj.class_name
    if class_name not in ctx.classes:
        raise RuntimeSimulationError(f"Class '{class_name}' is not defined.")

    class_node = ctx.classes[class_name]
    method_node = None
    for item in class_node.body:
        if isinstance(item, ast.FunctionDef) and item.name == method_name:
            method_node = item
            break

    if method_node is None:
        raise RuntimeSimulationError(
            f"'{class_name}' object has no method '{method_name}'"
        )

    # Prepare parameters: skip 'self'
    param_names = [a.arg for a in method_node.args.args]
    if param_names and param_names[0] == "self":
        param_names = param_names[1:]

    if len(param_names) != len(args):
        raise RuntimeSimulationError(
            f"Method '{method_name}' expects {len(param_names)} argument(s), "
            f"got {len(args)}."
        )

    # Save current variables, set up local scope
    saved_vars = copy.deepcopy(ctx.variables)
    ctx.variables["self"] = obj
    for pname, pval in zip(param_names, args):
        ctx.variables[pname] = pval

    result = None
    try:
        _exec_body(method_node.body, ctx)
    except _ReturnSignal as ret:
        result = ret.value

    # Capture the mutated self attrs before restoring scope.
    mutated_self = ctx.variables.get("self")
    mutated_attrs = mutated_self.attrs if isinstance(mutated_self, _SimObject) else None

    # Restore outer scope
    ctx.variables = saved_vars

    # Sync mutations made to `self` back into the restored scope.
    # saved_vars is a deep copy, so we must find the _SimObject copies
    # that correspond to `obj` (by class name match) and update their attrs.
    if mutated_attrs is not None:
        obj.attrs = mutated_attrs
        for var_name, var_val in ctx.variables.items():
            if isinstance(var_val, _SimObject) and var_val.class_name == obj.class_name:
                var_val.attrs = mutated_attrs

    return result


# ───────── user-defined function calls ─────────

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
    # Guard: cap string repetition to prevent memory bombs
    if isinstance(op, ast.Mult):
        if isinstance(left, str) and isinstance(right, int):
            if right * len(left) > MAX_STRING_LENGTH:
                raise RuntimeSimulationError(
                    f"String repetition would produce {right * len(left)} characters, "
                    f"exceeding the {MAX_STRING_LENGTH} character limit."
                )
        elif isinstance(right, str) and isinstance(left, int):
            if left * len(right) > MAX_STRING_LENGTH:
                raise RuntimeSimulationError(
                    f"String repetition would produce {left * len(right)} characters, "
                    f"exceeding the {MAX_STRING_LENGTH} character limit."
                )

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


def _is_method_call(node: ast.Call) -> bool:
    """Check if a call is a method call (obj.method())."""
    return isinstance(node.func, ast.Attribute)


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


# ────────────────────── streaming execution (Phase 8) ──────────────────────

_executor = ThreadPoolExecutor(max_workers=10)


def _simulate_with_callbacks(
    source: str,
    breakpoints: set[int],
    sync_on_step: Callable[[dict], None],
    sync_get_input: Callable[[str], str],
    sync_wait_resume: Callable[[int], None],
    cancelled: threading.Event,
) -> None:
    """
    Synchronous worker — runs the AST walker in a thread.

    Uses the three callback functions to communicate with the async layer:
      - sync_on_step:     pushes each step dict
      - sync_get_input:   blocks until the user provides input
      - sync_wait_resume: blocks until the user resumes from a breakpoint
    """
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        sync_on_step({
            "type": "STEP",
            "line": exc.lineno or 1,
            "code": "",
            "variables": {},
            "explanation": f"Syntax error: {exc.msg}",
            "output": None,
        })
        return

    source_lines = source.splitlines()
    ctx = _SimContext(
        source_lines,
        input_fn=sync_get_input,
        step_callback=sync_on_step,
        resume_fn=sync_wait_resume,
        breakpoints=breakpoints,
        cancelled=cancelled,
    )

    try:
        _exec_body(tree.body, ctx)
    except UnsupportedConstructError as exc:
        sync_on_step({
            "type": "STEP",
            "line": 0,
            "code": "",
            "variables": _make_json_safe(ctx.variables),
            "explanation": f"⚠️ Unsupported: {exc}",
            "output": None,
        })
    except RuntimeSimulationError as exc:
        sync_on_step({
            "type": "STEP",
            "line": 0,
            "code": "",
            "variables": _make_json_safe(ctx.variables),
            "explanation": f"❌ Runtime error: {exc}",
            "output": None,
        })


async def simulate_stream(
    source: str,
    breakpoints: set[int],
    on_step: Callable[[dict], Awaitable[None]],
    get_input: Callable[[str], Awaitable[str]],
    wait_resume: Callable[[int], Awaitable[None]],
) -> None:
    """
    Async bridge — runs the synchronous AST walker in a thread pool.

    Args:
        source:      Python source code to simulate.
        breakpoints: Set of line numbers where execution should pause.
        on_step:     Async callback invoked for each execution step.
        get_input:   Async callback that returns a string when the user provides input.
        wait_resume: Async callback that resolves when the user resumes from a breakpoint.
    """
    loop = asyncio.get_event_loop()
    steps_ready: asyncio.Queue[dict | None] = asyncio.Queue()
    cancelled = threading.Event()

    # Thread-safe wrappers — called from the synchronous worker thread
    _TIMEOUT = 300  # 5 minutes

    def sync_on_step(step: dict) -> None:
        asyncio.run_coroutine_threadsafe(steps_ready.put(step), loop).result(timeout=_TIMEOUT)

    def sync_get_input(prompt: str) -> str:
        # The ws.py get_input callback sends INPUT_REQUIRED to the client
        # and waits for INPUT_RESPONSE — no queue push needed here.
        future = asyncio.run_coroutine_threadsafe(get_input(prompt), loop)
        return future.result(timeout=_TIMEOUT)

    def sync_wait_resume(line: int) -> None:
        # The ws.py wait_resume callback sends BREAKPOINT_HIT to the client
        # and waits for RESUME — no queue push needed here.
        future = asyncio.run_coroutine_threadsafe(wait_resume(line), loop)
        future.result(timeout=_TIMEOUT)

    sentinel = object()

    def run_simulation() -> None:
        try:
            _simulate_with_callbacks(
                source, breakpoints,
                sync_on_step, sync_get_input, sync_wait_resume,
                cancelled,
            )
        except Exception as exc:
            sync_on_step({"type": "ERROR", "message": str(exc)})
        finally:
            asyncio.run_coroutine_threadsafe(steps_ready.put(sentinel), loop)

    _executor.submit(run_simulation)

    try:
        while True:
            item = await steps_ready.get()
            if item is sentinel:
                break
            # INPUT_REQUIRED and BREAKPOINT_HIT are already forwarded to
            # the WebSocket handler via the sync_get_input / sync_wait_resume
            # callbacks. We only need to forward regular STEP items here.
            if isinstance(item, dict) and item.get("type") == "STEP":
                await on_step(item)
    except Exception:
        cancelled.set()
        raise
