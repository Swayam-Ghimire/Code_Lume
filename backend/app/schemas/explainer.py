from __future__ import annotations
from pydantic import BaseModel


class ExplainerInput(BaseModel):
    code: str
    language: str = "python"


class ConceptItem(BaseModel):
    name: str
    description: str
    syntax_example: str | None = None
    topic_slug: str | None = None


class ExplainerOutput(BaseModel):
    explanation: str | None
    concepts: list[ConceptItem]
    language: str
    error: str | None = None


class ConceptDetailOutput(BaseModel):
    name: str
    description: str
    syntax_example: str | None = None
    code_example: str | None = None
    language: str
    topic_slug: str | None = None
