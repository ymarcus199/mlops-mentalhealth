"""Chat schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ChatMessageCreate(BaseModel):
    """Send a new chat message."""

    content: str = Field(..., min_length=1, max_length=2000)
    session_id: str | None = None  # If None, create a new session


class ChatMessageRead(BaseModel):
    """A chat message response."""

    id: str
    session_id: str
    role: str
    content: str
    language: str
    distress_level: str | None = None
    emotions: list[str] = Field(default_factory=list)
    crisis_flag: bool = False
    created_at: datetime


class ChatResponse(BaseModel):
    """Response from the chat endpoint."""

    reply: str
    session_id: str
    language: str
    distress_level: str | None = None
    emotions: list[str] = Field(default_factory=list)
    crisis: bool = False
    sos: dict | None = None
    suggested_resources: list[dict] = Field(default_factory=list)
    suggest_mood_entry: bool = False
