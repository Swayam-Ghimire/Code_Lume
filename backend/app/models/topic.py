"""Topic SQLAlchemy model — a single learning topic within a phase."""

from __future__ import annotations

from sqlalchemy import Integer, String, Text, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Topic(Base):
    __tablename__ = "topics"
    __table_args__ = (UniqueConstraint("phase_id", "slug", name="uq_topic_phase_slug"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    phase_id: Mapped[int] = mapped_column(Integer, ForeignKey("phases.id"), nullable=False)

    # ── Content ───────────────────────────────────────────────
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    syntax_example: Mapped[str] = mapped_column(Text, nullable=True)

    # ── Interactive layer ─────────────────────────────────────
    # live_example: runnable code shown step-by-step in the embedded visualizer
    live_example: Mapped[str] = mapped_column(Text, nullable=True)

    # challenge: optional coding task with automatic output checking
    challenge_desc: Mapped[str] = mapped_column(Text, nullable=True)
    challenge_start: Mapped[str] = mapped_column(Text, nullable=True)
    challenge_out: Mapped[str] = mapped_column(Text, nullable=True)

    # quiz: predict-the-output question
    quiz_code: Mapped[str] = mapped_column(Text, nullable=True)
    quiz_answer: Mapped[str] = mapped_column(Text, nullable=True)

    # ── Metadata ──────────────────────────────────────────────
    difficulty: Mapped[str] = mapped_column(String(20), default="beginner", nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)

    # Relationships
    phase = relationship("Phase", back_populates="topics")
    progress_records = relationship("UserProgress", back_populates="topic",
                                    cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Topic id={self.id} slug={self.slug}>"
