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
