"""User model."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class User(Base):
    """Application user (registered or guest)."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True, index=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_guest: Mapped[bool] = mapped_column(Boolean, default=False)
    language: Mapped[str] = mapped_column(String(2), default="en")
    consent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )

    # Relationships (cascade delete)
    mood_entries: Mapped[list[MoodEntry]] = relationship(
        "MoodEntry", back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    journal_entries: Mapped[list[JournalEntry]] = relationship(
        "JournalEntry", back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    chat_sessions: Mapped[list[ChatSession]] = relationship(
        "ChatSession", back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    screening_results: Mapped[list[ScreeningResult]] = relationship(
        "ScreeningResult", back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    nutrition_logs: Mapped[list[NutritionLog]] = relationship(
        "NutritionLog", back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )


# Import here to avoid circular import issues at module level
from app.models.chat import ChatSession  # noqa: E402, F401
from app.models.journal import JournalEntry  # noqa: E402, F401
from app.models.mood import MoodEntry  # noqa: E402, F401
from app.models.nutrition import NutritionLog  # noqa: E402, F401
from app.models.screening import ScreeningResult  # noqa: E402, F401
