"""Analysis Pydantic schemas."""

from datetime import datetime

from pydantic import BaseModel


class AnalysisOut(BaseModel):
    id: int
    code: str
    language: str
    trace_json: dict | list | None = None
    complexity: str | None = None
    created_at: datetime

    class Config:
        from_attributes = True
