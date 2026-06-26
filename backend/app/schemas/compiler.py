from __future__ import annotations
from pydantic import BaseModel


class RunInput(BaseModel):
    code: str
    language: str = "python"
    stdin: str = ""


class RunOutput(BaseModel):
    stdout: str
    stderr: str
    exit_code: int
    timed_out: bool
    compile_error: bool


class CheckInput(BaseModel):
    code: str
    language: str = "python"
    expected_output: str
    stdin: str = ""


class CheckOutput(BaseModel):
    passed: bool
    actual_output: str
    expected_output: str
    stdout: str
    stderr: str
    exit_code: int
    timed_out: bool
    compile_error: bool


class RuntimeInfo(BaseModel):
    language: str
    version: str
