"""Learning platform API routes — modules, phases, topics, progress."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
from app.api.deps import get_current_user, get_optional_user
from app.repositories import language_repo, phase_repo, topic_repo, progress_repo
from app.schemas.learn import (
    LanguageOut,
    PhaseOut,
    TopicListItem,
    TopicDetail,
    TopicNavItem,
    CompleteResponse,
    UnCompleteResponse,
    PhaseResetResponse,
    ProgressOut,
    LanguageProgress,
    PhaseProgress,
)

router = APIRouter(prefix="/learn", tags=["Learning"])


def _pct(completed: int, total: int) -> float:
    """Calculate completion percentage, rounded to one decimal."""
    if total == 0:
        return 0.0
    return round(completed / total * 100, 1)


@router.get("/modules", response_model=list[LanguageOut])
def get_modules(
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Return all languages with per-user completion progress."""
    languages = language_repo.get_all(db)
    result = []
    for lang in languages:
        total = topic_repo.get_topic_count_for_language(db, lang.id)
        completed = 0
        if current_user:
            completed, _ = progress_repo.get_language_completion(db, current_user.id, lang.id)
        result.append(LanguageOut(
            id=lang.id,
            name=lang.name,
            slug=lang.slug,
            icon=lang.icon,
            description=lang.description,
            total_topics=total,
            completed_topics=completed,
            completion_pct=_pct(completed, total),
        ))
    return result


@router.get("/modules/{language_slug}/phases", response_model=list[PhaseOut])
def get_phases(
    language_slug: str,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Return phases for a language with per-user completion progress."""
    lang = language_repo.get_by_slug(db, language_slug)
    if lang is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Language '{language_slug}' not found.",
        )
    phases = phase_repo.get_by_language_id(db, lang.id)
    result = []
    for phase in phases:
        total = topic_repo.get_topic_count_for_phase(db, phase.id)
        completed = 0
        if current_user:
            completed, _ = progress_repo.get_phase_completion(db, current_user.id, phase.id)
        result.append(PhaseOut(
            id=phase.id,
            name=phase.name,
            slug=phase.slug,
            level_order=phase.level_order,
            description=phase.description,
            topic_count=total,
            completed_count=completed,
            completion_pct=_pct(completed, total),
        ))
    return result


@router.get("/phases/{phase_id}/topics", response_model=list[TopicListItem])
def get_topics(
    phase_id: int,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Return all topics in a phase as a list."""
    phase = phase_repo.get_by_id(db, phase_id)
    if phase is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Phase {phase_id} not found.",
        )
    topics = topic_repo.get_by_phase_id(db, phase_id)
    completed_ids: set[int] = set()
    if current_user:
        completed_ids = progress_repo.get_completed_topic_ids(db, current_user.id)
    return [
        TopicListItem(
            id=t.id,
            title=t.title,
            slug=t.slug,
            difficulty=t.difficulty,
            order_index=t.order_index,
            is_completed=t.id in completed_ids,
        )
        for t in topics
    ]


@router.get("/topics/{slug}", response_model=TopicDetail)
def get_topic(
    slug: str,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Return full topic detail including content, interactive fields, and navigation."""
    topic = topic_repo.get_by_slug(db, slug)
    if topic is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Topic '{slug}' not found.",
        )

    is_completed = False
    if current_user:
        is_completed = progress_repo.is_complete(db, current_user.id, topic.id)

    siblings = topic_repo.get_by_phase_id(db, topic.phase_id)
    prev_topic = None
    next_topic = None
    for i, t in enumerate(siblings):
        if t.id == topic.id:
            if i > 0:
                prev_topic = TopicNavItem(slug=siblings[i - 1].slug, title=siblings[i - 1].title)
            if i < len(siblings) - 1:
                next_topic = TopicNavItem(slug=siblings[i + 1].slug, title=siblings[i + 1].title)
            break

    return TopicDetail(
        id=topic.id,
        title=topic.title,
        slug=topic.slug,
        difficulty=topic.difficulty,
        order_index=topic.order_index,
        content=topic.content,
        syntax_example=topic.syntax_example,
        live_example=topic.live_example,
        challenge_desc=topic.challenge_desc,
        challenge_start=topic.challenge_start,
        challenge_out=topic.challenge_out,
        quiz_code=topic.quiz_code,
        quiz_answer=topic.quiz_answer,
        is_completed=is_completed,
        prev_topic=prev_topic,
        next_topic=next_topic,
    )


@router.post("/topics/{slug}/complete", response_model=CompleteResponse)
def complete_topic(
    slug: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Mark a topic as complete for the current user (idempotent)."""
    topic = topic_repo.get_by_slug(db, slug)
    if topic is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Topic '{slug}' not found.",
        )
    progress_repo.mark_complete(db, current_user.id, topic.id)

    phase = phase_repo.get_by_id(db, topic.phase_id)
    phase_done, phase_total = progress_repo.get_phase_completion(db, current_user.id, topic.phase_id)
    lang_done, lang_total = progress_repo.get_language_completion(db, current_user.id, phase.language_id)

    return CompleteResponse(
        completed=True,
        phase_completion_pct=_pct(phase_done, phase_total),
        language_completion_pct=_pct(lang_done, lang_total),
    )


@router.delete("/topics/{slug}/complete", response_model=UnCompleteResponse)
def uncomplete_topic(
    slug: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Remove the completion record for a topic (idempotent)."""
    topic = topic_repo.get_by_slug(db, slug)
    if topic is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Topic '{slug}' not found.",
        )
    removed = progress_repo.unmark_complete(db, current_user.id, topic.id)

    phase = phase_repo.get_by_id(db, topic.phase_id)
    phase_done, phase_total = progress_repo.get_phase_completion(db, current_user.id, topic.phase_id)
    lang_done, lang_total = progress_repo.get_language_completion(db, current_user.id, phase.language_id)

    return UnCompleteResponse(
        removed=removed,
        phase_completion_pct=_pct(phase_done, phase_total),
        language_completion_pct=_pct(lang_done, lang_total),
    )


@router.delete("/phases/{phase_id}/progress", response_model=PhaseResetResponse)
def reset_phase_progress(
    phase_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Reset all completion records for the user within a phase."""
    phase = phase_repo.get_by_id(db, phase_id)
    if phase is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Phase {phase_id} not found.",
        )
    reset_count = progress_repo.reset_phase(db, current_user.id, phase_id)
    lang_done, lang_total = progress_repo.get_language_completion(db, current_user.id, phase.language_id)

    return PhaseResetResponse(
        reset_count=reset_count,
        phase_completion_pct=0.0,
        language_completion_pct=_pct(lang_done, lang_total),
    )


@router.get("/progress", response_model=ProgressOut)
def get_progress(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return full progress summary for the current user."""
    languages = language_repo.get_all(db)
    completed_ids = progress_repo.get_completed_topic_ids(db, current_user.id)
    total_topics = 0
    total_completed = 0
    language_data = []

    for lang in languages:
        phases = phase_repo.get_by_language_id(db, lang.id)
        lang_total = 0
        lang_completed = 0
        phase_data = []

        for phase in phases:
            topics = topic_repo.get_by_phase_id(db, phase.id)
            p_total = len(topics)
            p_completed = sum(1 for t in topics if t.id in completed_ids)
            lang_total += p_total
            lang_completed += p_completed
            phase_data.append(PhaseProgress(
                id=phase.id,
                name=phase.name,
                slug=phase.slug,
                completed=p_completed,
                total=p_total,
                pct=_pct(p_completed, p_total),
            ))

        total_topics += lang_total
        total_completed += lang_completed
        language_data.append(LanguageProgress(
            id=lang.id,
            name=lang.name,
            slug=lang.slug,
            icon=lang.icon,
            completed=lang_completed,
            total=lang_total,
            pct=_pct(lang_completed, lang_total),
            phases=phase_data,
        ))

    return ProgressOut(
        total_completed=total_completed,
        total_topics=total_topics,
        overall_pct=_pct(total_completed, total_topics),
        languages=language_data,
    )
