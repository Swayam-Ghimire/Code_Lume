"""Language repository — database access for programming languages."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.language import Language


def get_all(db: Session) -> list[Language]:
    """Return all languages ordered by order_index."""
    return db.query(Language).order_by(Language.order_index).all()


def get_by_slug(db: Session, slug: str) -> Language | None:
    """Return a language by its slug, e.g. 'python' or 'java'."""
    return db.query(Language).filter(Language.slug == slug).first()


def get_by_id(db: Session, language_id: int) -> Language | None:
    return db.query(Language).filter(Language.id == language_id).first()
