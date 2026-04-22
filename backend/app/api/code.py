"""Code execution API routes (validate, analyze, history)."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.code import CodeInput, ValidationResult, AnalyzeInput, AnalyzeResult
from app.schemas.analysis import AnalysisOut
from app.models.user import User
from app.api.deps import get_current_user
from app.services import analysis_service
from app.repositories import analysis_repo

router = APIRouter(prefix="/code", tags=["Code Analysis"])


@router.post("/validate", response_model=ValidationResult)
def validate_code(payload: CodeInput):
    """
    Live syntax validation endpoint.
    Used by the Monaco Editor to show squiggle lines while typing. Does not execute code.
    """
    return analysis_service.validate_syntax(payload.code)


@router.post("/analyze", response_model=AnalyzeResult)
async def analyze_code(
    payload: AnalyzeInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Main code analysis endpoint.
    Simulates step-by-step execution, calculates Big-O, and stores the history in the DB.
    """
    result = await analysis_service.perform_analysis(db, current_user.id, payload.code, payload.ai_mode)
    return result


@router.get("/analyses", response_model=list[AnalysisOut])
def get_user_analyses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Return the authenticated user's code execution history.
    """
    return analysis_repo.get_analyses_by_user(db, current_user.id)
