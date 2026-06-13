"""UserProgress repository — database access for topic completion tracking."""

from __future__ import annotations

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.progress import UserProgress
from app.models.topic import Topic
from app.models.phase import Phase


def mark_complete(db: Session, user_id: int, topic_id: int) -> UserProgress:
    """
    Mark a topic as complete for a user.
    If already complete, returns the existing record (idempotent).
    """
    existing = get_record(db, user_id, topic_id)
    if existing:
        return existing
    record = UserProgress(user_id=user_id, topic_id=topic_id)
    db.add(record)
    try:
        db.commit()
        db.refresh(record)
    except IntegrityError:
        db.rollback()
        # Race condition: another request completed it simultaneously
        return get_record(db, user_id, topic_id)
    return record


def unmark_complete(db: Session, user_id: int, topic_id: int) -> bool:
    """Remove a completion record. Returns True if a record was deleted."""
    record = get_record(db, user_id, topic_id)
    if record is None:
        return False
    db.delete(record)
    db.commit()
    return True


def reset_phase(db: Session, user_id: int, phase_id: int) -> int:
    """
    Remove all completion records for a user within a phase.
    Returns the number of records deleted.
    """
    topic_ids = (
        db.query(Topic.id)
        .filter(Topic.phase_id == phase_id)
        .subquery()
    )
    deleted = (
        db.query(UserProgress)
        .filter(
            UserProgress.user_id == user_id,
            UserProgress.topic_id.in_(topic_ids),
        )
        .delete(synchronize_session="fetch")
    )
    db.commit()
    return deleted


def get_record(db: Session, user_id: int, topic_id: int) -> UserProgress | None:
    """Return the completion record for a specific user + topic pair, or None."""
    return (
        db.query(UserProgress)
        .filter(UserProgress.user_id == user_id, UserProgress.topic_id == topic_id)
        .first()
    )


def is_complete(db: Session, user_id: int, topic_id: int) -> bool:
    """Return True if the user has completed this topic."""
    return get_record(db, user_id, topic_id) is not None


def get_completed_topic_ids(db: Session, user_id: int) -> set[int]:
    """Return the set of all topic IDs completed by a user."""
    results = (
        db.query(UserProgress.topic_id)
        .filter(UserProgress.user_id == user_id)
        .all()
    )
    return {row.topic_id for row in results}


def get_phase_completion(db: Session, user_id: int, phase_id: int) -> tuple[int, int]:
    """
    Return (completed_count, total_count) for a user within a phase.
    Example: (5, 12) means 5 of 12 topics completed.
    """
    total = db.query(Topic).filter(Topic.phase_id == phase_id).count()
    if total == 0:
        return 0, 0
    topic_ids = (
        db.query(Topic.id).filter(Topic.phase_id == phase_id).subquery()
    )
    completed = (
        db.query(UserProgress)
        .filter(
            UserProgress.user_id == user_id,
            UserProgress.topic_id.in_(topic_ids),
        )
        .count()
    )
    return completed, total


def get_language_completion(db: Session, user_id: int, language_id: int) -> tuple[int, int]:
    """
    Return (completed_count, total_count) for a user across an entire language.
    """
    topic_ids = (
        db.query(Topic.id)
        .join(Phase, Topic.phase_id == Phase.id)
        .filter(Phase.language_id == language_id)
        .subquery()
    )
    total = db.query(Topic).join(Phase).filter(Phase.language_id == language_id).count()
    if total == 0:
        return 0, 0
    completed = (
        db.query(UserProgress)
        .filter(
            UserProgress.user_id == user_id,
            UserProgress.topic_id.in_(topic_ids),
        )
        .count()
    )
    return completed, total


def get_all_progress(db: Session, user_id: int) -> list[UserProgress]:
    """Return all completion records for a user, newest first."""
    return (
        db.query(UserProgress)
        .filter(UserProgress.user_id == user_id)
        .order_by(UserProgress.completed_at.desc())
        .all()
    )
