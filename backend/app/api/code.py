"""Code execution API routes - language-agnostic."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.code import AnalyzeInput, AnalyzeResult, CodeInput, ValidationResult
from app.schemas.analysis import AnalysisOut
from app.models.user import User
from app.api.deps import get_current_user
from app.services import analysis_service
from app.services.ai_service import get_provider_status, generate_ai_explanation
from app.repositories import analysis_repo
from app.languages.registry import get_adapter, is_supported, list_languages

router = APIRouter(prefix="/code", tags=["Code Analysis"])


@router.get("/languages", response_model=list[dict])
def get_languages():
    """
    Return all registered language adapters.
    Used by the frontend to populate the language selector dropdown.
    This endpoint is public - no authentication required.
    """
    return list_languages()


@router.post("/validate", response_model=ValidationResult)
def validate_code(payload: CodeInput):
    """
    Live syntax validation. Called on every keystroke (debounced 500ms).
    Does not execute code. Fast path - no DB, no auth.
    """
    if not is_supported(payload.language):
        return ValidationResult(
            valid=False,
            error=f"Unsupported language: '{payload.language}'",
        )
    return analysis_service.validate_syntax(payload.code, payload.language)


@router.post("/analyze", response_model=AnalyzeResult)
async def analyze_code(
    payload: AnalyzeInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Full code analysis. Simulates execution, estimates complexity, persists result.
    """
    if not is_supported(payload.language):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Unsupported language: '{payload.language}'. "
                f"Supported: {[l['id'] for l in list_languages()]}"
            ),
        )
    result = await analysis_service.perform_analysis(
        db, current_user.id, payload.code, payload.language, payload.ai_mode
    )
    return result


@router.get("/analyses", response_model=list[AnalysisOut])
def get_user_analyses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return the authenticated user's full analysis history."""
    return analysis_repo.get_analyses_by_user(db, current_user.id)


@router.get("/ai-status")
async def ai_status():
    """
    Return the current AI provider status.
    Public endpoint — no authentication required.
    Used by the frontend to show/hide the AI toggle.
    """
    return await get_provider_status()


@router.post("/ai-explain")
async def ai_explain(
    payload: AnalyzeInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Generate an AI explanation for submitted code on demand.

    Used by the frontend after a WebSocket execution completes —
    the WebSocket does not generate AI explanations inline.
    The frontend calls this separately only if AI mode is toggled on.

    Returns {"explanation": str | None} — None if AI is not configured.
    """
    if not is_supported(payload.language):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unsupported language: '{payload.language}'",
        )

    # OPTIMIZATION: Check if we have a recent identical analysis with an AI summary
    existing = analysis_repo.get_latest_analysis_by_code(db, current_user.id, payload.code, payload.language)
    if existing and existing.ai_responses:
        # ai_responses is a list (relationship). Use the latest one.
        latest_reply = existing.ai_responses[-1]
        print(f"[api] Reusing existing AI summary from analysis {existing.id}")
        return {"explanation": latest_reply.ai_explanation}

    adapter = get_adapter(payload.language)
    trace = adapter.simulate(payload.code)
    complexity = adapter.estimate_complexity(payload.code)

    explanation = await generate_ai_explanation(
        code=payload.code,
        trace=trace,
        complexity=complexity,
        language=payload.language,
        db=db,
        analysis_id=existing.id if existing else None,
    )
    return {"explanation": explanation}
