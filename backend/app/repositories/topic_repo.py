"""Topic repository — database access for learning topics."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.topic import Topic
from app.models.phase import Phase
from app.models.language import Language


def get_by_phase_id(db: Session, phase_id: int) -> list[Topic]:
    """Return all topics for a phase, ordered by order_index."""
    return (
        db.query(Topic)
        .filter(Topic.phase_id == phase_id)
        .order_by(Topic.order_index)
        .all()
    )


def get_by_slug(db: Session, slug: str) -> Topic | None:
    """Return a topic by slug. Slugs are unique across the platform."""
    return db.query(Topic).filter(Topic.slug == slug).first()


def get_all_slugs_for_language(db: Session, language_slug: str) -> list[str]:
    """
    Return all topic slugs for a given language.
    Used by the AI explainer to inject valid cross-reference slugs into prompts.
    """
    results = (
        db.query(Topic.slug)
        .join(Phase, Topic.phase_id == Phase.id)
        .join(Language, Phase.language_id == Language.id)
        .filter(Language.slug == language_slug)
        .all()
    )
    return [row.slug for row in results]


def get_topic_count_for_phase(db: Session, phase_id: int) -> int:
    """Return the total number of topics in a phase."""
    return db.query(Topic).filter(Topic.phase_id == phase_id).count()


def get_topic_count_for_language(db: Session, language_id: int) -> int:
    """Return the total number of topics across all phases of a language."""
    return (
        db.query(Topic)
        .join(Phase, Topic.phase_id == Phase.id)
        .filter(Phase.language_id == language_id)
        .count()
    )
