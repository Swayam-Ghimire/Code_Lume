"""Phase repository — database access for language phases."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.phase import Phase


def get_by_language_id(db: Session, language_id: int) -> list[Phase]:
    """Return all phases for a language, ordered by level_order."""
    return (
        db.query(Phase)
        .filter(Phase.language_id == language_id)
        .order_by(Phase.level_order)
        .all()
    )


def get_by_id(db: Session, phase_id: int) -> Phase | None:
    return db.query(Phase).filter(Phase.id == phase_id).first()


def get_by_slugs(db: Session, language_slug: str, phase_slug: str) -> Phase | None:
    """Return a phase by language slug + phase slug combination."""
    from app.models.language import Language
    return (
        db.query(Phase)
        .join(Language, Phase.language_id == Language.id)
        .filter(Language.slug == language_slug, Phase.slug == phase_slug)
        .first()
    )
