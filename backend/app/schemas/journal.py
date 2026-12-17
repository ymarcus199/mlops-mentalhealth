"""Journal entry schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class JournalCreate(BaseModel):
    """Create a new journal entry."""

    title: str | None = Field(default=None, max_length=255)
    content: str = Field(..., min_length=1, max_length=10000)


class JournalRead(BaseModel):
    """A journal entry response."""

    id: str
    title: str | None = None
    content: str
    created_at: datetime
