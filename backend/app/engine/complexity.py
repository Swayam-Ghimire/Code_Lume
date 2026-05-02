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
"""

import ast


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

    return max_depth
