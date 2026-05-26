"""
Java AST-based step-by-step simulator.

Uses javalang to parse Java source and executes a safe, interpreted subset
of the language to generate CodeLume step traces.
"""

from __future__ import annotations

import javalang

from app.languages.java.explainer import (
    explain_assignment,
    explain_call,
    explain_declaration,
    explain_if,
    explain_loop,
    explain_print,
    explain_return,
)

MAX_LOOP_ITERATIONS = 200
MAX_TOTAL_STEPS = 1000


class SimulationError(Exception):
    """Base class for simulator errors."""


class UnsupportedConstructError(SimulationError):
    """Raised when the code uses a construct we don't support."""


class RuntimeSimulationError(SimulationError):
    """Raised for simulated runtime errors (e.g. division by zero)."""


class _ReturnSignal(Exception):
    def __init__(self, value: object):
        self.value = value


def simulate(source: str) -> list[dict]:
    """
    Parse and simulate the given Java source code.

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
        tree = javalang.parse.parse(source)
    except javalang.parser.JavaSyntaxError as exc:
        line = exc.at.position.line if exc.at and exc.at.position else 1
        return [_error_step(
            line,
            _line_text(source, line),
            f"Syntax error: {exc.description}",
        )]
    except javalang.tokenizer.LexerError as exc:
        line = getattr(exc, "position", None)
        line_no = line.line if line else 1
        return [_error_step(
            line_no,
            _line_text(source, line_no),
            f"Lexical error: {exc}",
        )]
    except Exception as exc:
        return [_error_step(0, "", f"Unexpected error: {exc}")]

    ctx = _SimContext(source)

    try:
        _exec_main(tree, ctx)
    except UnsupportedConstructError as exc:
        ctx.steps.append(_error_step(0, "", f"Unsupported: {exc}"))
    except RuntimeSimulationError as exc:
        ctx.steps.append(_error_step(0, "", f"Runtime error: {exc}"))
    except Exception as exc:
        ctx.steps.append(_error_step(0, "", f"Unexpected error: {exc}"))

    return ctx.steps


class _SimContext:
    def __init__(self, source: str):
        self.source_lines = source.splitlines()
        self.variables: dict[str, object] = {}
        self.methods: dict[str, javalang.tree.MethodDeclaration] = {}
        self.steps: list[dict] = []
        self.total_steps = 0

    def snapshot(self, line: int, explanation: str, output: str | None = None) -> None:
        self.total_steps += 1
        if self.total_steps > MAX_TOTAL_STEPS:
            raise RuntimeSimulationError("Execution exceeded maximum steps.")

        code = ""
        if 0 < line <= len(self.source_lines):
            code = self.source_lines[line - 1].rstrip()

        self.steps.append({
            "type": "STEP",
            "line": line,
            "code": code,
            "variables": _make_json_safe(self.variables),
            "explanation": explanation,
            "output": output,
        })


def _exec_main(tree: javalang.tree.CompilationUnit, ctx: _SimContext) -> None:
    main_class = next((t for t in tree.types if getattr(t, "name", None) == "Main"), None)
    if main_class is None:
        raise RuntimeSimulationError("Main class not found. Use 'public class Main'.")

    ctx.methods = {m.name: m for m in main_class.methods or []}
    main_method = ctx.methods.get("main")
    if main_method is None:
        raise RuntimeSimulationError("main() method not found in class Main.")

    _exec_block(main_method.body, ctx)


def _exec_block(body, ctx: _SimContext) -> None:
    if body is None:
        return
    if isinstance(body, list):
        for stmt in body:
            _exec_statement(stmt, ctx)
        return
    if hasattr(body, "statements"):
        for stmt in body.statements or []:
            _exec_statement(stmt, ctx)
        return
    _exec_statement(body, ctx)


def _exec_statement(node, ctx: _SimContext) -> None:
    if isinstance(node, javalang.tree.LocalVariableDeclaration):
        _exec_variable_declaration(node, ctx)
        return
    if isinstance(node, javalang.tree.VariableDeclaration):
        _exec_variable_declaration(node, ctx)
        return
    if isinstance(node, javalang.tree.StatementExpression):
        _exec_statement_expression(node, ctx)
        return
    if isinstance(node, javalang.tree.IfStatement):
        _exec_if(node, ctx)
        return
    if isinstance(node, javalang.tree.ForStatement):
        _exec_for(node, ctx)
        return
    if isinstance(node, javalang.tree.WhileStatement):
        _exec_while(node, ctx)
        return
    if isinstance(node, javalang.tree.ReturnStatement):
        _exec_return(node, ctx)
        return
    if isinstance(node, javalang.tree.BlockStatement):
        _exec_block(node, ctx)
        return
    if isinstance(node, javalang.tree.EmptyStatement):
        return

    raise UnsupportedConstructError(f"Statement '{type(node).__name__}' is not supported.")


def _exec_variable_declaration(node, ctx: _SimContext, line_override: int | None = None) -> None:
    pairs = []
    for declarator in node.declarators or []:
        if declarator.initializer is not None:
            value = _eval_expr(declarator.initializer, ctx)
        else:
            value = _default_for_type(getattr(node, "type", None))
        ctx.variables[declarator.name] = value
        pairs.append((declarator.name, value))

    line = line_override or _line(node)
    ctx.snapshot(line, explain_declaration(pairs))


def _exec_statement_expression(node, ctx: _SimContext) -> None:
    expr = node.expression
    line = _line(node)

    if isinstance(expr, javalang.tree.Assignment):
        value = _eval_expr(expr.value, ctx)
        _assign(expr.expressionl, value, expr.type, ctx)
        target_str = _target_to_str(expr.expressionl)
        ctx.snapshot(line, explain_assignment(target_str, value))
        return

    if isinstance(expr, javalang.tree.MethodInvocation):
        output = _exec_method_invocation(expr, ctx)
        if output is not None:
            ctx.snapshot(line, explain_print(output), output=output)
        else:
            ctx.snapshot(line, explain_call(expr.member))
        return

    if isinstance(expr, javalang.tree.MemberReference):
        if _apply_member_update(expr, ctx):
            ctx.snapshot(line, explain_assignment(expr.member, ctx.variables.get(expr.member)))
            return

    raise UnsupportedConstructError(f"Expression '{type(expr).__name__}' is not supported.")


def _exec_if(node: javalang.tree.IfStatement, ctx: _SimContext) -> None:
    condition = bool(_eval_expr(node.condition, ctx))
    line = _line(node)
    ctx.snapshot(line, explain_if(condition))

    if condition:
        _exec_block(node.then_statement, ctx)
    else:
        _exec_block(node.else_statement, ctx)


def _exec_for(node: javalang.tree.ForStatement, ctx: _SimContext) -> None:
    line = _line(node)
    control = node.control

    if isinstance(control, javalang.tree.ForControl):
        if control.init is not None:
            if isinstance(control.init, list):
                for init_stmt in control.init:
                    _exec_statement_expression(init_stmt, ctx)
            else:
                _exec_variable_declaration(control.init, ctx, line_override=line)

        iteration = 0
        while True:
            if iteration >= MAX_LOOP_ITERATIONS:
                raise RuntimeSimulationError("Loop exceeded max iterations.")

            if control.condition is not None and not bool(_eval_expr(control.condition, ctx)):
                break

            ctx.snapshot(line, explain_loop("for", iteration))
            _exec_block(node.body, ctx)

            for update in control.update or []:
                _exec_update(update, ctx)

            iteration += 1
        return

    if isinstance(control, javalang.tree.EnhancedForControl):
        iterable = _eval_expr(control.iterable, ctx)
        if not isinstance(iterable, list):
            raise RuntimeSimulationError("Enhanced for loop requires an array.")

        var_decl = control.var
        if not var_decl.declarators:
            raise RuntimeSimulationError("Enhanced for loop variable missing.")

        var_name = var_decl.declarators[0].name
        iteration = 0
        for item in iterable:
            if iteration >= MAX_LOOP_ITERATIONS:
                raise RuntimeSimulationError("Loop exceeded max iterations.")
            ctx.variables[var_name] = item
            ctx.snapshot(line, explain_loop("for", iteration))
            _exec_block(node.body, ctx)
            iteration += 1
        return

    raise UnsupportedConstructError("Unsupported for-loop control.")


def _exec_while(node: javalang.tree.WhileStatement, ctx: _SimContext) -> None:
    line = _line(node)
    iteration = 0
    while True:
        if iteration >= MAX_LOOP_ITERATIONS:
            raise RuntimeSimulationError("Loop exceeded max iterations.")
        if not bool(_eval_expr(node.condition, ctx)):
            break
        ctx.snapshot(line, explain_loop("while", iteration))
        _exec_block(node.body, ctx)
        iteration += 1


def _exec_return(node: javalang.tree.ReturnStatement, ctx: _SimContext) -> None:
    value = _eval_expr(node.expression, ctx) if node.expression is not None else None
    line = _line(node)
    ctx.snapshot(line, explain_return(value))
    raise _ReturnSignal(value)


def _exec_update(node, ctx: _SimContext) -> None:
    if isinstance(node, javalang.tree.Assignment):
        value = _eval_expr(node.value, ctx)
        _assign(node.expressionl, value, node.type, ctx)
        return
    if isinstance(node, javalang.tree.MemberReference):
        _apply_member_update(node, ctx)
        return
    if isinstance(node, javalang.tree.MethodInvocation):
        _exec_method_invocation(node, ctx)
        return
    raise UnsupportedConstructError(f"Update '{type(node).__name__}' is not supported.")


def _exec_method_invocation(node: javalang.tree.MethodInvocation, ctx: _SimContext) -> str | None:
    if node.qualifier == "System.out" and node.member in ("println", "print"):
        values = [_eval_expr(arg, ctx) for arg in node.arguments or []]
        output = " ".join(str(v) for v in values)
        return output

    method = ctx.methods.get(node.member)
    if method is None:
        raise RuntimeSimulationError(f"Function '{node.member}' is not defined.")

    args = [_eval_expr(arg, ctx) for arg in node.arguments or []]
    _call_method(method, args, ctx)
    return None


def _call_method(method: javalang.tree.MethodDeclaration, args: list[object], ctx: _SimContext) -> object:
    param_names = [p.name for p in method.parameters or []]
    local_vars = dict(zip(param_names, args))

    saved_vars = ctx.variables
    ctx.variables = local_vars

    try:
        _exec_block(method.body, ctx)
    except _ReturnSignal as rs:
        return rs.value
    finally:
        ctx.variables = saved_vars

    return None


def _eval_expr(node, ctx: _SimContext) -> object:
    if node is None:
        return None

    if isinstance(node, javalang.tree.Literal):
        return _eval_literal(node)

    if isinstance(node, javalang.tree.MemberReference):
        return _eval_member_reference(node, ctx)

    if isinstance(node, javalang.tree.BinaryOperation):
        left = _eval_expr(node.operandl, ctx)
        right = _eval_expr(node.operandr, ctx)
        return _apply_binary_op(node.operator, left, right)

    if isinstance(node, javalang.tree.MethodInvocation):
        method = ctx.methods.get(node.member)
        if method is None:
            raise RuntimeSimulationError(f"Function '{node.member}' is not defined.")
        args = [_eval_expr(arg, ctx) for arg in node.arguments or []]
        return _call_method(method, args, ctx)

    if isinstance(node, javalang.tree.ArrayInitializer):
        return [_eval_expr(item, ctx) for item in node.initializers or []]

    if isinstance(node, javalang.tree.ArrayCreator):
        if node.initializer is not None:
            return _eval_expr(node.initializer, ctx)
        if node.dimensions:
            size = _eval_expr(node.dimensions[0], ctx)
            return [None for _ in range(int(size))]
        return []

    raise UnsupportedConstructError(f"Expression '{type(node).__name__}' is not supported.")


def _eval_member_reference(node: javalang.tree.MemberReference, ctx: _SimContext) -> object:
    qualifier = node.qualifier or ""
    if qualifier and node.member == "length":
        base = ctx.variables.get(qualifier)
        if isinstance(base, list):
            length_value = len(base)
            return _apply_unary_ops(node.prefix_operators or [], length_value)
        raise RuntimeSimulationError(f"'{qualifier}.length' used on non-array.")

    if qualifier:
        raise UnsupportedConstructError(f"Member reference '{qualifier}.{node.member}' not supported.")

    if node.member not in ctx.variables:
        raise RuntimeSimulationError(f"Variable '{node.member}' is not defined.")

    value = ctx.variables[node.member]
    value = _apply_selectors(value, node.selectors or [], ctx)
    return _apply_member_ops(node, value, ctx)


def _apply_selectors(value: object, selectors: list, ctx: _SimContext) -> object:
    current = value
    for selector in selectors:
        if isinstance(selector, javalang.tree.ArraySelector):
            idx = _eval_expr(selector.index, ctx)
            current = current[int(idx)]
        else:
            raise UnsupportedConstructError("Only array selectors are supported.")
    return current


def _eval_literal(node: javalang.tree.Literal) -> object:
    value = _parse_literal(node.value)
    return _apply_unary_ops(node.prefix_operators or [], value)


def _apply_member_ops(node: javalang.tree.MemberReference, value: object, ctx: _SimContext) -> object:
    prefix_ops = node.prefix_operators or []
    postfix_ops = node.postfix_operators or []

    has_inc_dec = any(op in ("++", "--") for op in prefix_ops + postfix_ops)
    if not has_inc_dec:
        return _apply_unary_ops(prefix_ops, value)

    if node.qualifier:
        raise UnsupportedConstructError("Increment/decrement on qualified names is not supported.")

    if node.selectors:
        target, idx = _resolve_array_target(node, ctx)
        return _apply_inc_dec(target, idx, value, prefix_ops, postfix_ops)

    name = node.member
    return _apply_inc_dec(ctx.variables, name, value, prefix_ops, postfix_ops)


def _apply_unary_ops(ops: list[str], value: object) -> object:
    result = value
    for op in ops:
        if op == "!":
            result = not bool(result)
        elif op == "+":
            result = +result
        elif op == "-":
            result = -result
        else:
            raise UnsupportedConstructError(f"Unary operator '{op}' is not supported.")
    return result


def _resolve_array_target(node: javalang.tree.MemberReference, ctx: _SimContext):
    base = ctx.variables.get(node.member)
    if base is None:
        raise RuntimeSimulationError(f"Variable '{node.member}' is not defined.")
    if not isinstance(base, list):
        raise RuntimeSimulationError("Array selector used on non-array.")

    target = base
    selectors = node.selectors or []
    for selector in selectors[:-1]:
        if isinstance(selector, javalang.tree.ArraySelector):
            idx = _eval_expr(selector.index, ctx)
            target = target[int(idx)]
        else:
            raise UnsupportedConstructError("Only array selectors are supported.")

    last = selectors[-1]
    if not isinstance(last, javalang.tree.ArraySelector):
        raise UnsupportedConstructError("Only array selectors are supported.")
    idx = int(_eval_expr(last.index, ctx))
    return target, idx


def _apply_inc_dec(target, key, current_value: object, prefix_ops: list[str], postfix_ops: list[str]) -> object:
    if "++" in prefix_ops:
        new_value = current_value + 1
        target[key] = new_value
        return new_value
    if "--" in prefix_ops:
        new_value = current_value - 1
        target[key] = new_value
        return new_value
    if "++" in postfix_ops:
        target[key] = current_value + 1
        return current_value
    if "--" in postfix_ops:
        target[key] = current_value - 1
        return current_value

    return current_value


def _assign(target, value: object, op: str, ctx: _SimContext) -> None:
    if isinstance(target, javalang.tree.MemberReference):
        _assign_member_reference(target, value, op, ctx)
        return

    raise UnsupportedConstructError("Assignment target not supported.")


def _assign_member_reference(node: javalang.tree.MemberReference, value: object, op: str, ctx: _SimContext) -> None:
    qualifier = node.qualifier or ""
    if qualifier:
        raise UnsupportedConstructError("Qualified assignments are not supported.")

    name = node.member
    if not node.selectors:
        if op != "=":
            current = ctx.variables.get(name)
            value = _apply_assignment_op(op, current, value)
        ctx.variables[name] = value
        return

    base = ctx.variables.get(name)
    if base is None:
        raise RuntimeSimulationError(f"Variable '{name}' is not defined.")

    target = base
    selectors = node.selectors or []
    for selector in selectors[:-1]:
        if isinstance(selector, javalang.tree.ArraySelector):
            idx = _eval_expr(selector.index, ctx)
            target = target[int(idx)]
        else:
            raise UnsupportedConstructError("Only array selectors are supported.")

    last = selectors[-1]
    if not isinstance(last, javalang.tree.ArraySelector):
        raise UnsupportedConstructError("Only array selectors are supported.")
    idx = int(_eval_expr(last.index, ctx))

    if op != "=":
        current = target[idx]
        value = _apply_assignment_op(op, current, value)

    target[idx] = value


def _apply_member_update(node: javalang.tree.MemberReference, ctx: _SimContext) -> bool:
    qualifier = node.qualifier or ""
    if qualifier:
        return False

    name = node.member
    if name not in ctx.variables:
        raise RuntimeSimulationError(f"Variable '{name}' is not defined.")

    value = ctx.variables[name]
    if "++" in (node.postfix_operators or []):
        ctx.variables[name] = value + 1
        return True
    if "--" in (node.postfix_operators or []):
        ctx.variables[name] = value - 1
        return True
    if "++" in (node.prefix_operators or []):
        ctx.variables[name] = value + 1
        return True
    if "--" in (node.prefix_operators or []):
        ctx.variables[name] = value - 1
        return True

    return False


def _apply_binary_op(op: str, left: object, right: object) -> object:
    if op == "+":
        if isinstance(left, str) or isinstance(right, str):
            return f"{left}{right}"
        return left + right
    if op == "-":
        return left - right
    if op == "*":
        return left * right
    if op == "/":
        return left / right
    if op == "%":
        return left % right
    if op == "<":
        return left < right
    if op == "<=":
        return left <= right
    if op == ">":
        return left > right
    if op == ">=":
        return left >= right
    if op == "==":
        return left == right
    if op == "!=":
        return left != right
    if op == "&&":
        return bool(left) and bool(right)
    if op == "||":
        return bool(left) or bool(right)

    raise UnsupportedConstructError(f"Operator '{op}' is not supported.")


def _apply_assignment_op(op: str, current: object, value: object) -> object:
    if op == "+=":
        return _apply_binary_op("+", current, value)
    if op == "-=":
        return _apply_binary_op("-", current, value)
    if op == "*=":
        return _apply_binary_op("*", current, value)
    if op == "/=":
        return _apply_binary_op("/", current, value)
    if op == "%=":
        return _apply_binary_op("%", current, value)
    if op == "=":
        return value

    raise UnsupportedConstructError(f"Assignment operator '{op}' is not supported.")


def _parse_literal(value: str) -> object:
    if value is None:
        return None
    if value.startswith("\"") and value.endswith("\""):
        return value[1:-1]
    if value.startswith("'") and value.endswith("'"):
        return value[1:-1]
    if value in ("true", "false"):
        return value == "true"
    if value == "null":
        return None
    if "." in value:
        try:
            return float(value)
        except ValueError:
            return value
    try:
        return int(value)
    except ValueError:
        return value


def _default_for_type(type_node) -> object:
    if type_node is None:
        return None
    name = getattr(type_node, "name", "")
    if name in ("int", "long", "short", "byte"):
        return 0
    if name in ("double", "float"):
        return 0.0
    if name == "boolean":
        return False
    return None


def _line(node) -> int:
    position = getattr(node, "position", None)
    if position is None:
        return 0
    return position.line


def _line_text(source: str, line: int) -> str:
    lines = source.splitlines()
    if 0 < line <= len(lines):
        return lines[line - 1].rstrip()
    return ""


def _target_to_str(node) -> str:
    if isinstance(node, javalang.tree.MemberReference):
        base = node.member
        if node.selectors:
            return f"{base}[...]"
        return base
    return "?"


def _make_json_safe(value: object) -> object:
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, list):
        return [_make_json_safe(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _make_json_safe(v) for k, v in value.items()}
    return str(value)


def _error_step(line: int, code: str, message: str) -> dict:
    return {
        "type": "STEP",
        "line": line,
        "code": code,
        "variables": {},
        "explanation": f"❌ {message}",
        "output": None,
    }
