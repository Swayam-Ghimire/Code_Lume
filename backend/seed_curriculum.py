"""
Curriculum seed script.

Populates the database with all learning content for Python and Java.
Safe to run multiple times — skips records that already exist.

Usage:
    cd backend
    python seed_curriculum.py
"""

from __future__ import annotations

import sys
import os

# Allow running from the backend/ directory without installing the package
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.core.database import SessionLocal, engine, Base
import app.models  # noqa: F401 — ensure all models are registered

Base.metadata.create_all(bind=engine)


def seed():
    db = SessionLocal()
    try:
        _seed_all(db)
    finally:
        db.close()


def _get_or_create_language(db, data: dict):
    from app.models.language import Language
    existing = db.query(Language).filter(Language.slug == data["slug"]).first()
    if existing:
        return existing
    lang = Language(**data)
    db.add(lang)
    db.commit()
    db.refresh(lang)
    return lang


def _get_or_create_phase(db, language_id: int, data: dict):
    from app.models.phase import Phase
    existing = db.query(Phase).filter(
        Phase.language_id == language_id,
        Phase.slug == data["slug"]
    ).first()
    if existing:
        return existing
    phase = Phase(language_id=language_id, **data)
    db.add(phase)
    db.commit()
    db.refresh(phase)
    return phase


def _get_or_create_topic(db, phase_id: int, data: dict):
    from app.models.topic import Topic
    existing = db.query(Topic).filter(
        Topic.phase_id == phase_id,
        Topic.slug == data["slug"]
    ).first()
    if existing:
        for key, value in data.items():
            setattr(existing, key, value)
        db.commit()
        db.refresh(existing)
        return existing
    topic = Topic(phase_id=phase_id, **data)
    db.add(topic)
    db.commit()
    db.refresh(topic)
    return topic


def _seed_all(db):
    total_topics = 0
    from seed_data import CURRICULUM

    for lang_data in CURRICULUM:
        lang = _get_or_create_language(db, {
            "name":        lang_data["name"],
            "slug":        lang_data["slug"],
            "description": lang_data["description"],
            "icon":        lang_data["icon"],
            "order_index": lang_data["order_index"],
        })
        print(f"[seed] Seeding {lang.name}...")

        for phase_data in lang_data["phases"]:
            phase = _get_or_create_phase(db, lang.id, {
                "name":        phase_data["name"],
                "slug":        phase_data["slug"],
                "level_order": phase_data["level_order"],
                "description": phase_data["description"],
            })
            print(f"[seed]   Phase: {phase.name} ({len(phase_data['topics'])} topics)")

            for topic_data in phase_data["topics"]:
                _get_or_create_topic(db, phase.id, topic_data)
                print(f"[seed]     OK {topic_data['slug']}")
                total_topics += 1

    print(f"\n[seed] Done. 2 languages, 5 phases, {total_topics} topics seeded.")

if __name__ == "__main__":
    seed()
