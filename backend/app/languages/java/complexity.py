"""
Java Big-O complexity estimator using the AST.

Counts loop nesting depth based on ForStatement and WhileStatement nodes.
"""

from __future__ import annotations

import javalang


def analyze_complexity(source: str) -> str:
    try:
        tree = javalang.parse.parse(source)
    except Exception:
        return "O(?)"

    max_depth = _walk(tree, current_depth=0)

    if max_depth == 0:
        return "O(1)"
    if max_depth == 1:
        return "O(n)"
    return f"O(n^{max_depth})"


def _walk(node, current_depth: int) -> int:
    max_depth = current_depth

    if isinstance(node, (javalang.tree.ForStatement, javalang.tree.WhileStatement)):
        current_depth += 1
        max_depth = max(max_depth, current_depth)

    for child in _iter_children(node):
        depth = _walk(child, current_depth)
        if depth > max_depth:
            max_depth = depth

    return max_depth


def _iter_children(node):
    if node is None:
        return []
    if isinstance(node, list):
        return [child for child in node if child is not None]

    children = getattr(node, "children", None)
    if children is None:
        return []

    result = []
    for child in children:
        if child is None:
            continue
        if isinstance(child, list):
            result.extend([c for c in child if c is not None])
        else:
            result.append(child)
    return result
