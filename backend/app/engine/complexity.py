"""
Big-O Complexity Analyzer.

Walks the AST to determine loop nesting depth and returns an estimated
Big-O complexity string.

Counts the following as loop-equivalent nodes:
    - ast.For
    - ast.While
    - ast.ListComp  (comprehensions are implicit loops)
    - ast.SetComp
    - ast.DictComp
    - ast.GeneratorExp

Also detects expensive built-in method calls (e.g. .insert(), .sort())
inside loop bodies and bumps the effective nesting depth accordingly.
"""

import ast


# ────────────────────── method complexity hints ──────────────────────

# Methods with O(n) or worse complexity.
# When called INSIDE a loop body, they add +1 to the effective nesting depth.
_METHOD_COMPLEXITIES: dict[str, int] = {
    # O(n) list methods — shifting/scanning the entire list
    "insert": 1,
    "remove": 1,
    "index": 1,
    "count": 1,
    "reverse": 1,
    # O(n log n) — still bumps depth inside a loop to O(n²)
    "sort": 1,
    # O(n) string methods
    "find": 1,
    "replace": 1,
    "split": 1,
    "join": 1,
}


# ────────────────────── public API ──────────────────────


def analyze_complexity(source: str) -> str:
    """
    Analyze Python source code and return an estimated Big-O complexity.

    Rules:
        - No loops           → O(1)
        - Single-level loop  → O(n)
        - Nested loops       → O(n^k) where k = max nesting depth
    """
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return "O(?)"

    max_depth = _walk_for_loops(tree, current_depth=0)

    if max_depth == 0:
        return "O(1)"
    elif max_depth == 1:
        return "O(n)"
    else:
        return f"O(n^{max_depth})"


# ────────────────────── loop-equivalent node types ──────────────────────

_LOOP_NODES = (ast.For, ast.While, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)


def _walk_for_loops(node: ast.AST, current_depth: int) -> int:
    """Recursively find the maximum loop-nesting depth."""
    max_depth = current_depth

    for child in ast.iter_child_nodes(node):
        if isinstance(child, _LOOP_NODES):
            depth = _walk_for_loops(child, current_depth + 1)
            max_depth = max(max_depth, depth)
        else:
            depth = _walk_for_loops(child, current_depth)
            max_depth = max(max_depth, depth)

    # Check for expensive method calls inside loop bodies.
    # Only applies when we are already inside at least one loop (current_depth >= 1).
    if current_depth >= 1:
        method_cost = _detect_expensive_methods(node)
        if method_cost > 0:
            max_depth = max(max_depth, current_depth + method_cost)

    return max_depth


# ────────────────────── expensive method detection ──────────────────────


def _detect_expensive_methods(node: ast.AST) -> int:
    """
    Inspect a node for method calls that have non-O(1) complexity.

    Returns the maximum additional depth cost found among direct children.
    Only scans ast.Expr → ast.Call → ast.Attribute patterns.
    """
    max_cost = 0

    for child in ast.iter_child_nodes(node):
        # Pattern: expr_statement wrapping a call like `lst.insert(0, x)`
        if isinstance(child, ast.Expr) and isinstance(child.value, ast.Call):
            call_node = child.value
            if isinstance(call_node.func, ast.Attribute):
                method_name = call_node.func.attr
                cost = _METHOD_COMPLEXITIES.get(method_name, 0)
                max_cost = max(max_cost, cost)

        # Also check assignments like `result = lst.index(x)` inside loops
        if isinstance(child, ast.Assign) and isinstance(child.value, ast.Call):
            call_node = child.value
            if isinstance(call_node.func, ast.Attribute):
                method_name = call_node.func.attr
                cost = _METHOD_COMPLEXITIES.get(method_name, 0)
                max_cost = max(max_cost, cost)

    return max_cost
