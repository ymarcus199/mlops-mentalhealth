"""User schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class UserRead(BaseModel):
    """Public user profile."""

    id: str
    email: str | None = None
    is_guest: bool
    language: str
    consent_at: datetime | None = None
    created_at: datetime


class UserUpdate(BaseModel):
    """User profile update (partial)."""

    language: str | None = Field(default=None, pattern=r"^(en|hi|kn)$")
    consent_at: datetime | None = None
