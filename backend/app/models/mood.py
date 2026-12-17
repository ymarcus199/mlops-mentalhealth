"""Mood entry model."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class MoodEntry(Base):
    """A user's mood log entry."""

    __tablename__ = "mood_entries"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    score: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-5
    emotion_tags: Mapped[str] = mapped_column(Text, default="[]")  # JSON list
    note: Mapped[str | None] = mapped_column(Text, nullable=True)  # Encrypted
    source: Mapped[str] = mapped_column(String(10), default="manual")  # manual|chat
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )

    user: Mapped[User] = relationship("User", back_populates="mood_entries")


from app.models.user import User  # noqa: E402, F401
