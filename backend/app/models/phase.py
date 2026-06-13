"""Phase SQLAlchemy model — a level within a language (Basic, Intermediate, Advanced)."""

from __future__ import annotations

from sqlalchemy import Integer, String, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Phase(Base):
    __tablename__ = "phases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    language_id: Mapped[int] = mapped_column(Integer, ForeignKey("languages.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    slug: Mapped[str] = mapped_column(String(50), nullable=False)
    level_order: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)

    # Relationships
    language = relationship("Language", back_populates="phases")
    topics = relationship("Topic", back_populates="phase", cascade="all, delete-orphan",
                          order_by="Topic.order_index")

    def __repr__(self) -> str:
        return f"<Phase id={self.id} slug={self.slug} language_id={self.language_id}>"
