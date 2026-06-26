"""Language SQLAlchemy model — represents a programming language on the platform."""

from __future__ import annotations

from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Language(Base):
    __tablename__ = "languages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    slug: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    icon: Mapped[str] = mapped_column(String(10), nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, default=0)

    # Relationships
    phases = relationship("Phase", back_populates="language", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Language id={self.id} slug={self.slug}>"
