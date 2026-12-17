"""Mood entry schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class MoodCreate(BaseModel):
    """Create a new mood entry."""

    score: int = Field(..., ge=1, le=5)
    emotion_tags: list[str] = Field(default_factory=list)
    note: str | None = Field(default=None, max_length=2000)
    source: str = Field(default="manual", pattern=r"^(manual|chat)$")


class MoodRead(BaseModel):
    """A mood entry response."""

    id: str
    score: int
    emotion_tags: list[str]
    note: str | None = None
    source: str
    created_at: datetime


class MoodSummary(BaseModel):
    """Mood summary with insights."""

    weekly_average: float | None = None
    total_entries: int = 0
    best_day: str | None = None
    worst_day: str | None = None
    trend: str | None = None  # up|down|stable|null
    current_streak: int = 0
    insights: list[str] = Field(default_factory=list)
