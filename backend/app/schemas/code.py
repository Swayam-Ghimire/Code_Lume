"""Code-related Pydantic schemas (validate / analyze requests & responses)."""

from pydantic import BaseModel


class CodeInput(BaseModel):
    code: str


class AnalyzeInput(BaseModel):
    code: str
    ai_mode: bool = False


class ValidationResult(BaseModel):
    valid: bool
    error: str | None = None
    line: int | None = None
    col: int | None = None


class ExecutionStep(BaseModel):
    line: int
    code: str
    variables: dict
    explanation: str
    output: str | None = None


class AnalyzeResult(BaseModel):
    complexity: str
    steps: list[ExecutionStep]
    ai_explanation: str | None = None
    error: str | None = None
