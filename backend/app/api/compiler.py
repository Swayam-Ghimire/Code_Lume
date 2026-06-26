from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app.schemas.compiler import CheckInput, CheckOutput, RunInput, RunOutput, RuntimeInfo
from app.services import compiler_service

router = APIRouter(prefix="/compiler", tags=["Compiler"])


@router.post("/run", response_model=RunOutput)
async def run_code(payload: RunInput):
    if not compiler_service.is_supported(payload.language):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Unsupported language '{payload.language}'. "
                f"Supported: {compiler_service.supported_languages()}"
            ),
        )
    return await compiler_service.run_code(
        code=payload.code,
        language=payload.language,
        stdin=payload.stdin,
    )


@router.post("/check", response_model=CheckOutput)
async def check_output(payload: CheckInput):
    if not compiler_service.is_supported(payload.language):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Unsupported language '{payload.language}'. "
                f"Supported: {compiler_service.supported_languages()}"
            ),
        )
    return await compiler_service.check_output(
        code=payload.code,
        language=payload.language,
        expected_output=payload.expected_output,
        stdin=payload.stdin,
    )


@router.get("/languages", response_model=list[RuntimeInfo])
def get_languages():
    return [
        RuntimeInfo(language=lang, version=info["version"])
        for lang, info in compiler_service.PISTON_RUNTIMES.items()
    ]
