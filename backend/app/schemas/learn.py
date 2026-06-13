"""Pydantic response models for the learning API."""

from __future__ import annotations
from pydantic import BaseModel


class TopicNavItem(BaseModel):
    slug: str
    title: str


class LanguageOut(BaseModel):
    id: int
    name: str
    slug: str
    icon: str | None
    description: str | None
    total_topics: int
    completed_topics: int
    completion_pct: float

    class Config:
        from_attributes = True


class PhaseOut(BaseModel):
    id: int
    name: str
    slug: str
    level_order: int
    description: str | None
    topic_count: int
    completed_count: int
    completion_pct: float

    class Config:
        from_attributes = True


class TopicListItem(BaseModel):
    id: int
    title: str
    slug: str
    difficulty: str
    order_index: int
    is_completed: bool

    class Config:
        from_attributes = True


class TopicDetail(BaseModel):
    id: int
    title: str
    slug: str
    difficulty: str
    order_index: int
    content: str
    syntax_example: str | None
    live_example: str | None
    challenge_desc: str | None
    challenge_start: str | None
    challenge_out: str | None
    quiz_code: str | None
    quiz_answer: str | None
    is_completed: bool
    prev_topic: TopicNavItem | None
    next_topic: TopicNavItem | None

    class Config:
        from_attributes = True


class CompleteResponse(BaseModel):
    completed: bool
    phase_completion_pct: float
    language_completion_pct: float


class UnCompleteResponse(BaseModel):
    removed: bool
    phase_completion_pct: float
    language_completion_pct: float


class PhaseResetResponse(BaseModel):
    reset_count: int
    phase_completion_pct: float
    language_completion_pct: float


class PhaseProgress(BaseModel):
    id: int
    name: str
    slug: str
    completed: int
    total: int
    pct: float


class LanguageProgress(BaseModel):
    id: int
    name: str
    slug: str
    icon: str | None
    completed: int
    total: int
    pct: float
    phases: list[PhaseProgress]


class ProgressOut(BaseModel):
    total_completed: int
    total_topics: int
    overall_pct: float
    languages: list[LanguageProgress]
