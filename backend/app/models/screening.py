"""Screening result model (PHQ-9 / GAD-7)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class ScreeningResult(Base):
    """A completed self-assessment (PHQ-9 or GAD-7)."""

    __tablename__ = "screening_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    type: Mapped[str] = mapped_column(String(5), nullable=False)  # phq9|gad7
    answers: Mapped[str] = mapped_column(Text, nullable=False)  # JSON list of ints
    total: Mapped[int] = mapped_column(Integer, nullable=False)
    severity_label: Mapped[str] = mapped_column(String(30), nullable=False)
    item9_flag: Mapped[bool] = mapped_column(Boolean, default=False)  # PHQ-9 only
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )

    user: Mapped[User] = relationship("User", back_populates="screening_results")


from app.models.user import User  # noqa: E402, F401
