"""
Analysis Service.

Orchestrates the entire code analysis workflow:
1. Syntax validation
2. Execution simulation (getting the trace)
3. Big-O complexity estimation
4. Database persistence
"""

import ast
from sqlalchemy.orm import Session

from app.schemas.code import ValidationResult, AnalyzeResult
from app.engine.simulator import simulate
from app.engine.complexity import analyze_complexity
from app.repositories import analysis_repo


def validate_syntax(code: str) -> ValidationResult:
    """Check if the given Python code is syntactically valid."""
    try:
        ast.parse(code)
        return ValidationResult(valid=True)
    except SyntaxError as e:
        return ValidationResult(
            valid=False,
            error=e.msg,
            line=e.lineno,
            col=e.offset,
        )


async def perform_analysis(db: Session, user_id: int, code: str, ai_mode: bool) -> AnalyzeResult:
    """
    Perform a complete code analysis.
    """
    # 1. Validate syntax
    val = validate_syntax(code)
    if not val.valid:
        return AnalyzeResult(
            complexity="O(?)",
            steps=[],
            error=f"Syntax error at line {val.line}: {val.error}"
        )

    # If the code contains interactive input() calls, we cannot run the
    # non-interactive HTTP analysis because it has no way to supply values.
    # Instruct the user to use the WebSocket-based Visualize flow instead.
    try:
        tree = ast.parse(code)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "input":
                return AnalyzeResult(
                    complexity="O(?)",
                    steps=[],
                    error=("Code uses input() which requires interactive input. "
                           "Use the Visualize (WebSocket) flow to run this code and provide inputs.")
                )
    except Exception:
        # Fallback: if parsing here fails for any unexpected reason, continue
        # — syntax was already validated above.
        pass

    # 2. Simulate Execution
    trace = simulate(code)

    # 3. Analyze Complexity
    complexity = analyze_complexity(code)

    # 4. Optional AI Mode (Placeholder)
    ai_explanation = None
    if ai_mode:
        from app.services.ai_service import generate_ai_explanation
        ai_explanation = await generate_ai_explanation(code, trace, complexity)

    # 5. Save to database
    analysis_repo.create_analysis(
        db=db,
        user_id=user_id,
        code=code,
        trace_json=trace,
        complexity=complexity,
        language="python"
    )

    return AnalyzeResult(
        complexity=complexity,
        steps=trace,  # type: ignore (matches structure)
        ai_explanation=ai_explanation,
    )
