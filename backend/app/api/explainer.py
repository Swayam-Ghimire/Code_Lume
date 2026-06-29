from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.languages.registry import is_supported
from app.schemas.explainer import ConceptDetailOutput, ExplainerInput, ExplainerOutput
from app.services import explainer_service

router = APIRouter(prefix="/explainer", tags=["Explainer"])


@router.post("/analyze", response_model=ExplainerOutput)
async def analyze_code(payload: ExplainerInput, db: Session = Depends(get_db)):
    if not is_supported(payload.language):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail=f"Unsupported language '{payload.language}'.")
    return await explainer_service.analyze_code(payload.code, payload.language, db)


@router.get("/concept/{name}", response_model=ConceptDetailOutput)
async def get_concept(
    name: str,
    language: str = Query(default="python"),
    db: Session = Depends(get_db),
):
    if not is_supported(language):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail=f"Unsupported language '{language}'.")
    return await explainer_service.explain_concept(name, language, db)
