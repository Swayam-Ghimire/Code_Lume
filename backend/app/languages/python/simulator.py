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

from app.languages.python.explainer import explain_node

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
        iterator = iter(iterable)
    except TypeError:
        raise RuntimeSimulationError(f"'{type(iterable).__name__}' object is not iterable")

    iteration = 0
    for item in iterator:
        if iteration >= MAX_LOOP_ITERATIONS:
            raise RuntimeSimulationError("Loop exceeded max iterations (possible infinite loop).")
        _assign_target(node.target, item, ctx)
        explanation = explain_node(node, ctx.variables, iteration=iteration)
        ctx.snapshot(node, explanation)
        _exec_body(node.body, ctx)
        iteration += 1

    if node.orelse:
        _exec_body(node.orelse, ctx)


def _exec_while(node: ast.While, ctx: _SimContext):
    iteration = 0
    while True:
        if iteration >= MAX_LOOP_ITERATIONS:
            raise RuntimeSimulationError("While loop exceeded max iterations (possible infinite loop).")
        cond = _eval_expr(node.test, ctx)
        if not cond:
            break
        explanation = explain_node(node, ctx.variables, iteration=iteration)
        ctx.snapshot(node, explanation)
        _exec_body(node.body, ctx)
        iteration += 1

    if node.orelse:
        _exec_body(node.orelse, ctx)


# ───────── conditionals ─────────


def _exec_if(node: ast.If, ctx: _SimContext):
    condition = _eval_expr(node.test, ctx)
    if condition:
        explanation = explain_node(node, ctx.variables, branch=True)
        ctx.snapshot(node, explanation)
        _exec_body(node.body, ctx)
    else:
        explanation = explain_node(node, ctx.variables, branch=False)
        ctx.snapshot(node, explanation)
        _exec_body(node.orelse, ctx)


# ───────── functions ─────────


def _exec_function_def(node: ast.FunctionDef, ctx: _SimContext):
    ctx.functions[node.name] = node
    explanation = explain_node(node, ctx.variables)
    ctx.snapshot(node, explanation)


def _call_function(node: ast.Call, ctx: _SimContext) -> Any:
    if not isinstance(node.func, ast.Name):
        raise UnsupportedConstructError("Only simple function calls are supported.")

    fn_name = node.func.id
    if fn_name not in ctx.functions:
        raise RuntimeSimulationError(f"Function '{fn_name}' is not defined.")

    fn_def = ctx.functions[fn_name]

    # map args -> params
    local_vars = {}
    for param, arg in zip(fn_def.args.args, node.args):
        local_vars[param.arg] = _eval_expr(arg, ctx)

    # Save current state and run function body in a new local scope
    saved_vars = copy.deepcopy(ctx.variables)
    ctx.variables.update(local_vars)

    try:
        _exec_body(fn_def.body, ctx)
    except _ReturnSignal as rs:
        return rs.value
    finally:
        ctx.variables = saved_vars

    return None


# ───────── classes / OOP ─────────


def _exec_class_def(node: ast.ClassDef, ctx: _SimContext):
    ctx.classes[node.name] = node
    method_names = [n.name for n in node.body if isinstance(n, ast.FunctionDef)]
    explanation = explain_node(node, ctx.variables, method_names=method_names)
    ctx.snapshot(node, explanation)


def _instantiate_class(node: ast.Call, ctx: _SimContext) -> _SimObject:
    assert isinstance(node.func, ast.Name)
    class_name = node.func.id
    if class_name not in ctx.classes:
        raise RuntimeSimulationError(f"Class '{class_name}' is not defined.")

    class_def = ctx.classes[class_name]
    obj = _SimObject(class_name)

    # Find __init__ and call it if present
    init_fn = None
    for item in class_def.body:
        if isinstance(item, ast.FunctionDef) and item.name == "__init__":
            init_fn = item
            break

    if init_fn:
        # Bind self and args
        saved_vars = copy.deepcopy(ctx.variables)
        ctx.variables["self"] = obj

        for param, arg in zip(init_fn.args.args[1:], node.args):
            ctx.variables[param.arg] = _eval_expr(arg, ctx)

        try:
            _exec_body(init_fn.body, ctx)
        finally:
            # Persist changes to self.attrs back to original object
            if "self" in ctx.variables and isinstance(ctx.variables["self"], _SimObject):
                obj.attrs.update(ctx.variables["self"].attrs)
            ctx.variables = saved_vars

    return obj


def _call_instance_method(node: ast.Call, ctx: _SimContext) -> Any:
    attr = node.func
    assert isinstance(attr, ast.Attribute)
    obj = _eval_expr(attr.value, ctx)
    if not isinstance(obj, _SimObject):
        raise RuntimeSimulationError("Instance method call on non-object.")

    method_name = attr.attr
    class_def = ctx.classes.get(obj.class_name)
    if class_def is None:
        raise RuntimeSimulationError(f"Class '{obj.class_name}' is not defined.")

    method_def = None
    for item in class_def.body:
        if isinstance(item, ast.FunctionDef) and item.name == method_name:
            method_def = item
            break

    if method_def is None:
        raise RuntimeSimulationError(
            f"Method '{method_name}' not found on class '{obj.class_name}'."
        )

    saved_vars = copy.deepcopy(ctx.variables)
    ctx.variables["self"] = obj

    # map args -> params (skip self)
    for param, arg in zip(method_def.args.args[1:], node.args):
        ctx.variables[param.arg] = _eval_expr(arg, ctx)

    # Explain method dispatch
    ctx.snapshot(node, explain_node(node, ctx.variables))

    try:
        _exec_body(method_def.body, ctx)
    except _ReturnSignal as rs:
        return_value = rs.value
    finally:
        mutated_self = ctx.variables.get("self")
        ctx.variables = saved_vars
        # Persist mutated attrs back into original object and all references
        if isinstance(mutated_self, _SimObject):
            obj.attrs.update(mutated_self.attrs)
            for key, val in ctx.variables.items():
                if isinstance(val, _SimObject) and val is obj:
                    val.attrs.update(mutated_self.attrs)

    return return_value


# ───────── return ─────────


class _ReturnSignal(Exception):
    def __init__(self, value: Any):
        self.value = value


def _exec_return(node: ast.Return, ctx: _SimContext):
    value = _eval_expr(node.value, ctx) if node.value else None
    explanation = explain_node(node, ctx.variables)
    ctx.snapshot(node, explanation)
    raise _ReturnSignal(value)


# ───────── expression evaluation ─────────


def _eval_expr(node: ast.AST, ctx: _SimContext) -> Any:
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return _eval_joined_str(node, ctx)
    if isinstance(node, ast.FormattedValue):
        return _eval_formatted_value(node, ctx)
    if isinstance(node, ast.Name):
        if node.id in ctx.variables:
            return ctx.variables[node.id]
        raise RuntimeSimulationError(f"Variable '{node.id}' is not defined.")
    if isinstance(node, ast.BinOp):
        left = _eval_expr(node.left, ctx)
        right = _eval_expr(node.right, ctx)
        return _apply_binop(node.op, left, right)
    if isinstance(node, ast.UnaryOp):
        return _apply_unaryop(node.op, _eval_expr(node.operand, ctx))
    if isinstance(node, ast.Call):
        return _eval_call(node, ctx)
    if isinstance(node, ast.Compare):
        return _eval_compare(node, ctx)
    if isinstance(node, ast.BoolOp):
        return _eval_boolop(node, ctx)
    if isinstance(node, ast.List):
        return [_eval_expr(elt, ctx) for elt in node.elts]
    if isinstance(node, ast.Tuple):
        return tuple(_eval_expr(elt, ctx) for elt in node.elts)
    if isinstance(node, ast.Set):
        return set(_eval_expr(elt, ctx) for elt in node.elts)
    if isinstance(node, ast.Dict):
        return {_eval_expr(k, ctx): _eval_expr(v, ctx) for k, v in zip(node.keys, node.values)}
    if isinstance(node, ast.Attribute):
        obj = _eval_expr(node.value, ctx)
        if isinstance(obj, _SimObject):
            if node.attr in obj.attrs:
                return obj.attrs[node.attr]
            raise RuntimeSimulationError(f"Attribute '{node.attr}' not found on object.")
        raise UnsupportedConstructError(
            "Attribute access is only supported on class instances (obj.attr)."
        )
    if isinstance(node, ast.Subscript):
        obj = _eval_expr(node.value, ctx)
        key = _eval_expr(node.slice, ctx)
        try:
            return obj[key]
        except (IndexError, KeyError, TypeError) as e:
            raise RuntimeSimulationError(str(e))
    if isinstance(node, ast.ListComp):
        return _eval_list_comp(node, ctx)
    if isinstance(node, ast.SetComp):
        return _eval_set_comp(node, ctx)
    if isinstance(node, ast.DictComp):
        return _eval_dict_comp(node, ctx)
    if isinstance(node, ast.GeneratorExp):
        return _eval_generator_exp(node, ctx)

    raise UnsupportedConstructError(
        f"Expression '{type(node).__name__}' is not supported."
    )


# ───────── expression helpers ─────────


def _eval_call(node: ast.Call, ctx: _SimContext) -> Any:
    # built-in print()
    if _is_print_call(node):
        values = [_eval_expr(arg, ctx) for arg in node.args]
        return " ".join(str(v) for v in values)

    # built-in len()
    if _is_len_call(node):
        if not node.args:
            raise RuntimeSimulationError("len() missing required argument.")
        value = _eval_expr(node.args[0], ctx)
        try:
            return len(value)
        except Exception as exc:
            raise RuntimeSimulationError(str(exc))

    # built-in range()
    if _is_range_call(node):
        args = [_eval_expr(arg, ctx) for arg in node.args]
        try:
            return range(*args)
        except Exception as exc:
            raise RuntimeSimulationError(str(exc))

    # built-in input()
    if _is_input_call(node):
        prompt = ""
        if node.args:
            prompt = str(_eval_expr(node.args[0], ctx))
        return ctx.input_fn(prompt)

    # class instantiation
    if isinstance(node.func, ast.Name) and node.func.id in ctx.classes:
        return _instantiate_class(node, ctx)

    # instance method calls
    if _is_method_call(node):
        return _call_instance_method(node, ctx)

    # user-defined functions
    if isinstance(node.func, ast.Name):
        return _call_function(node, ctx)

    # list / dict / str method calls (mutations allowed)
    if isinstance(node.func, ast.Attribute):
        return _call_builtin_method(node, ctx)

    raise UnsupportedConstructError("Unsupported function call.")


def _eval_compare(node: ast.Compare, ctx: _SimContext) -> bool:
    left = _eval_expr(node.left, ctx)
    for op, comparator in zip(node.ops, node.comparators):
        right = _eval_expr(comparator, ctx)
        if not _apply_compare(op, left, right):
            return False
        left = right
    return True


def _eval_boolop(node: ast.BoolOp, ctx: _SimContext) -> bool:
    if isinstance(node.op, ast.And):
        return all(_eval_expr(v, ctx) for v in node.values)
    if isinstance(node.op, ast.Or):
        return any(_eval_expr(v, ctx) for v in node.values)
    raise UnsupportedConstructError("Unsupported boolean operation.")


def _eval_joined_str(node: ast.JoinedStr, ctx: _SimContext) -> str:
    parts = []
    for value in node.values:
        parts.append(str(_eval_expr(value, ctx)))
    return "".join(parts)


def _eval_formatted_value(node: ast.FormattedValue, ctx: _SimContext) -> str:
    value = _eval_expr(node.value, ctx)
    conversion = node.conversion
    if conversion == 114:  # !r
        value = repr(value)
    elif conversion == 97:  # !a
        value = ascii(value)
    else:
        value = str(value)

    if node.format_spec is None:
        return value

    try:
        spec = str(_eval_expr(node.format_spec, ctx))
        return format(value, spec)
    except Exception:
        return value


# ───────── comprehension evaluation ─────────


def _eval_list_comp(node: ast.ListComp, ctx: _SimContext) -> list:
    return _eval_comp(node, ctx, comp_type="list")


def _eval_set_comp(node: ast.SetComp, ctx: _SimContext) -> set:
    return set(_eval_comp(node, ctx, comp_type="set"))


def _eval_dict_comp(node: ast.DictComp, ctx: _SimContext) -> dict:
    return _eval_comp(node, ctx, comp_type="dict")


def _eval_generator_exp(node: ast.GeneratorExp, ctx: _SimContext):
    return _eval_comp(node, ctx, comp_type="generator")


def _eval_comp(node: ast.AST, ctx: _SimContext, comp_type: str):
    """Generic comprehension evaluator."""

    # Setup
    if comp_type == "list":
        result = []
    elif comp_type == "set":
        result = set()
    elif comp_type == "dict":
        result = {}
    else:
        result = []

    # Only support single 'for' generator for now
    gen = node.generators[0]
    iter_values = _eval_expr(gen.iter, ctx)

    for item in iter_values:
        _assign_target(gen.target, item, ctx)
        if gen.ifs:
            cond = all(_eval_expr(c, ctx) for c in gen.ifs)
            if not cond:
                continue

        if comp_type == "list":
            result.append(_eval_expr(node.elt, ctx))
        elif comp_type == "set":
            result.add(_eval_expr(node.elt, ctx))
        elif comp_type == "dict":
            key = _eval_expr(node.key, ctx)
            val = _eval_expr(node.value, ctx)
            result[key] = val
        else:
            result.append(_eval_expr(node.elt, ctx))

    # Explain comprehension
    if comp_type == "list":
        explanation = _explain_comp(node, ctx, "list")
    elif comp_type == "set":
        explanation = _explain_comp(node, ctx, "set")
    elif comp_type == "dict":
        explanation = _explain_comp(node, ctx, "dict")
    else:
        explanation = _explain_comp(node, ctx, "generator")

    # Create a synthetic snapshot on the comprehension line
    lineno = getattr(node, "lineno", 0)
    fake_node = ast.Pass()
    fake_node.lineno = lineno
    ctx.snapshot(fake_node, explanation)

    return result


def _explain_comp(node: ast.AST, ctx: _SimContext, comp_type: str) -> str:
    gen = node.generators[0]
    iter_src = _target_name(gen.iter)
    if comp_type == "list":
        return f"Building a list comprehension over {iter_src}"
    if comp_type == "set":
        return f"Building a set comprehension over {iter_src}"
    if comp_type == "dict":
        return f"Building a dict comprehension over {iter_src}"
    return f"Building a generator expression over {iter_src}"


# ───────── built-in methods ─────────


def _call_builtin_method(node: ast.Call, ctx: _SimContext) -> Any:
    attr = node.func
    assert isinstance(attr, ast.Attribute)
    obj = _eval_expr(attr.value, ctx)
    method_name = attr.attr

    # string methods
    if isinstance(obj, str):
        return _call_str_method(obj, method_name, node.args, ctx)

    # list methods
    if isinstance(obj, list):
        return _call_list_method(obj, method_name, node.args, ctx)

    # dict methods
    if isinstance(obj, dict):
        return _call_dict_method(obj, method_name, node.args, ctx)

    # set methods
    if isinstance(obj, set):
        return _call_set_method(obj, method_name, node.args, ctx)

    raise UnsupportedConstructError(
        f"Method '{method_name}' on type '{type(obj).__name__}' is not supported."
    )


def _call_str_method(obj: str, method: str, args: list[ast.AST], ctx: _SimContext):
    if method == "split":
        sep = _eval_expr(args[0], ctx) if args else None
        return obj.split(sep)
    if method == "replace":
        old = _eval_expr(args[0], ctx)
        new = _eval_expr(args[1], ctx)
        return obj.replace(old, new)
    if method == "join":
        iterable = _eval_expr(args[0], ctx)
        return obj.join(iterable)
    raise UnsupportedConstructError(f"String method '{method}' not supported.")


def _call_list_method(obj: list, method: str, args: list[ast.AST], ctx: _SimContext):
    if method == "append":
        obj.append(_eval_expr(args[0], ctx))
        return None
    if method == "pop":
        if args:
            return obj.pop(_eval_expr(args[0], ctx))
        return obj.pop()
    if method == "insert":
        idx = _eval_expr(args[0], ctx)
        val = _eval_expr(args[1], ctx)
        obj.insert(idx, val)
        return None
    if method == "remove":
        val = _eval_expr(args[0], ctx)
        obj.remove(val)
        return None
    if method == "sort":
        obj.sort()
        return None
    if method == "reverse":
        obj.reverse()
        return None
    if method == "extend":
        items = _eval_expr(args[0], ctx)
        obj.extend(items)
        return None
    if method == "clear":
        obj.clear()
        return None
    raise UnsupportedConstructError(f"List method '{method}' not supported.")


def _call_dict_method(obj: dict, method: str, args: list[ast.AST], ctx: _SimContext):
    if method == "get":
        key = _eval_expr(args[0], ctx)
        default = _eval_expr(args[1], ctx) if len(args) > 1 else None
        return obj.get(key, default)
    if method == "keys":
        return list(obj.keys())
    if method == "values":
        return list(obj.values())
    if method == "items":
        return list(obj.items())
    if method == "update":
        update_dict = _eval_expr(args[0], ctx)
        obj.update(update_dict)
        return None
    if method == "clear":
        obj.clear()
        return None
    raise UnsupportedConstructError(f"Dict method '{method}' not supported.")


def _call_set_method(obj: set, method: str, args: list[ast.AST], ctx: _SimContext):
    if method == "add":
        obj.add(_eval_expr(args[0], ctx))
        return None
    if method == "remove":
        obj.remove(_eval_expr(args[0], ctx))
        return None
    if method == "discard":
        obj.discard(_eval_expr(args[0], ctx))
        return None
    if method == "clear":
        obj.clear()
        return None
    raise UnsupportedConstructError(f"Set method '{method}' not supported.")


# ───────── built-in operations ─────────


def _apply_binop(op: ast.AST, left: Any, right: Any):
    op_map = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
    }
    for op_type, func in op_map.items():
        if isinstance(op, op_type):
            try:
                return func(left, right)
            except Exception as e:
                raise RuntimeSimulationError(str(e))
    raise UnsupportedConstructError(f"Binary operator '{type(op).__name__}' not supported.")


def _apply_unaryop(op: ast.AST, operand: Any):
    op_map = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
        ast.Not: operator.not_,
    }
    for op_type, func in op_map.items():
        if isinstance(op, op_type):
            try:
                return func(operand)
            except Exception as e:
                raise RuntimeSimulationError(str(e))
    raise UnsupportedConstructError(f"Unary operator '{type(op).__name__}' not supported.")


def _apply_compare(op: ast.AST, left: Any, right: Any) -> bool:
    if isinstance(op, ast.Eq):
        return left == right
    if isinstance(op, ast.NotEq):
        return left != right
    if isinstance(op, ast.Lt):
        return left < right
    if isinstance(op, ast.LtE):
        return left <= right
    if isinstance(op, ast.Gt):
        return left > right
    if isinstance(op, ast.GtE):
        return left >= right
    if isinstance(op, ast.In):
        return left in right
    if isinstance(op, ast.NotIn):
        return left not in right
    raise UnsupportedConstructError(f"Comparison '{type(op).__name__}' not supported.")


# ───────── helpers ─────────


def _is_print_call(node: ast.Call) -> bool:
    return isinstance(node.func, ast.Name) and node.func.id == "print"


def _is_input_call(node: ast.Call) -> bool:
    return isinstance(node.func, ast.Name) and node.func.id == "input"


def _is_len_call(node: ast.Call) -> bool:
    return isinstance(node.func, ast.Name) and node.func.id == "len"


def _is_range_call(node: ast.Call) -> bool:
    return isinstance(node.func, ast.Name) and node.func.id == "range"


def _is_method_call(node: ast.Call) -> bool:
    return isinstance(node.func, ast.Attribute)


def _target_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Subscript):
        return _target_name(node.value)
    return "?"


# ────────────────────── streaming API (WebSocket) ──────────────────────


@dataclass
class _PendingStep:
    step: dict


@dataclass
class _PendingError:
    error: str


def _simulate_with_callbacks(
    source: str,
    on_step: Callable[[dict], None],
    input_fn: Callable[[str], str],
    resume_fn: Callable[[int], None],
    breakpoints: set[int],
    cancelled: threading.Event,
) -> None:
    """Run the simulator with injected callbacks (thread-safe)."""
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        on_step({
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
        input_fn=input_fn,
        step_callback=on_step,
        resume_fn=resume_fn,
        breakpoints=breakpoints,
        cancelled=cancelled,
    )

    try:
        _exec_body(tree.body, ctx)
    except UnsupportedConstructError as exc:
        on_step({
            "type": "STEP",
            "line": 0,
            "code": "",
            "variables": _make_json_safe(ctx.variables),
            "explanation": f"⚠️ Unsupported: {exc}",
            "output": None,
        })
    except RuntimeSimulationError as exc:
        on_step({
            "type": "STEP",
            "line": 0,
            "code": "",
            "variables": _make_json_safe(ctx.variables),
            "explanation": f"❌ Runtime error: {exc}",
            "output": None,
        })
    except Exception as exc:
        on_step({
            "type": "STEP",
            "line": 0,
            "code": "",
            "variables": _make_json_safe(ctx.variables),
            "explanation": f"❌ Unexpected error: {exc}",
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
    Run the simulator in a background thread and stream each step asynchronously.

    get_input and wait_resume are async callbacks that bridge to WebSocket I/O.
    """
    loop = asyncio.get_event_loop()
    steps_ready: asyncio.Queue = asyncio.Queue()
    cancelled = threading.Event()

    def sync_on_step(step: dict) -> None:
        asyncio.run_coroutine_threadsafe(steps_ready.put(_PendingStep(step)), loop)

    def sync_get_input(prompt: str) -> str:
        fut = asyncio.run_coroutine_threadsafe(get_input(prompt), loop)
        return fut.result(timeout=300)

    def sync_wait_resume(line: int) -> None:
        fut = asyncio.run_coroutine_threadsafe(wait_resume(line), loop)
        fut.result(timeout=300)

    executor = ThreadPoolExecutor(max_workers=10)

    future = loop.run_in_executor(
        executor,
        _simulate_with_callbacks,
        source,
        sync_on_step,
        sync_get_input,
        sync_wait_resume,
        breakpoints,
        cancelled,
    )

    while True:
        # Wait for a step or completion
        try:
            item = await asyncio.wait_for(steps_ready.get(), timeout=0.1)
        except asyncio.TimeoutError:
            # If the thread completed and queue is empty, exit
            if future.done():
                break
            continue

        if isinstance(item, _PendingStep):
            await on_step(item.step)
        elif isinstance(item, _PendingError):
            await on_step({
                "type": "STEP",
                "line": 0,
                "code": "",
                "variables": {},
                "explanation": f"❌ {item.error}",
                "output": None,
            })

    # Clean shutdown if connection closed early
    if future.cancelled():
        cancelled.set()
