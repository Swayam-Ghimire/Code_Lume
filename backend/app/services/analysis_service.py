"""
Analysis Service.

Language-agnostic orchestration layer. Works with any registered adapter.
Never imports language-specific code directly.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.languages.registry import get_adapter
from app.schemas.code import AnalyzeResult, ValidationResult
from app.repositories import analysis_repo
from app.services.step_ai_service import build_step_ai_map, enrich_trace_with_ai


def validate_syntax(code: str, language: str = "python") -> ValidationResult:
    """
    Validate syntax for the given language.
    Called by the HTTP /code/validate endpoint and debounced editor events.
    """
    adapter = get_adapter(language)
    return adapter.validate(code)


async def perform_analysis(
    db: Session,
    user_id: int,
    code: str,
    language: str,
    ai_mode: bool,
) -> AnalyzeResult:
    """
    Full analysis pipeline for the HTTP /code/analyze endpoint.

    Steps:
      1. Get the correct language adapter
      2. Validate syntax - return early on error
      3. Run simulation (full trace)
      4. Estimate complexity
      5. Persist to database (before AI so we have the analysis ID)
      6. Optional AI explanation
      7. Return result
    """
    adapter = get_adapter(language)

    # 1. Validate
    val = adapter.validate(code)
    if not val.valid:
        return AnalyzeResult(
            complexity="O(?)",
            steps=[],
            error=f"Syntax error at line {val.line}: {val.error}",
        )

    # 2. Simulate
    trace = adapter.simulate(code)

    # 3. Complexity
    complexity = adapter.estimate_complexity(code)

    # 4. Step-level AI enrichment (best-effort, stored with the trace)
    step_map = await build_step_ai_map(code, trace, language, complexity)
    trace = enrich_trace_with_ai(trace, step_map)

    # 5. Persist the enriched trace
    saved = analysis_repo.create_analysis(
        db=db,
        user_id=user_id,
        code=code,
        trace_json=trace,
        complexity=complexity,
        language=language,
    )

    # 6. AI (optional — overall summary; separate from step-level explanations)
    ai_explanation = None
    if ai_mode:
        from app.services.ai_service import generate_ai_explanation
        ai_explanation = await generate_ai_explanation(
            code=code,
            trace=trace,
            complexity=complexity,
            language=language,
            db=db,
            analysis_id=saved.id,
        )

    return AnalyzeResult(
        complexity=complexity,
        steps=trace,  # type: ignore
        ai_explanation=ai_explanation,
    )
