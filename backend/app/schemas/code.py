"""Code-related Pydantic schemas."""

from pydantic import BaseModel, Field


class CodeInput(BaseModel):
    code: str
    language: str = Field(
        default="python",
        description="Language identifier, e.g. 'python', 'java'",
    )


class AnalyzeInput(BaseModel):
    code: str
    language: str = Field(default="python")
    ai_mode: bool = False


class ValidationResult(BaseModel):
    valid: bool
    error: str | None = None
    line: int | None = None
    col: int | None = None


class ExecutionStep(BaseModel):
    step_index: int | None = None
    line: int
    code: str
    variables: dict
    explanation: str
    ai_explanation: str | None = None
    output: str | None = None


class AnalyzeResult(BaseModel):
    complexity: str
    steps: list[ExecutionStep]
    ai_explanation: str | None = None
    error: str | None = None
