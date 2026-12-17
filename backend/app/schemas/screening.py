"""Screening (PHQ-9, GAD-7) schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator


class ScreeningQuestion(BaseModel):
    """A single screening question."""

    index: int
    text: str
    options: list[dict[str, str | int]]


class ScreeningQuestionnaire(BaseModel):
    """Full questionnaire for a screening type."""

    type: str
    title: str
    description: str
    questions: list[ScreeningQuestion]
    needs_native_review: bool = False


class ScreeningSubmit(BaseModel):
    """Submit screening answers."""

    answers: list[int] = Field(..., min_length=1)

    @field_validator("answers")
    @classmethod
    def validate_answers(cls, v: list[int]) -> list[int]:
        for a in v:
            if not 0 <= a <= 3:
                raise ValueError(f"Each answer must be 0-3, got {a}")
        return v


class ScreeningResultRead(BaseModel):
    """Screening result response."""

    id: str
    type: str
    answers: list[int]
    total: int
    severity_label: str
    item9_flag: bool
    interpretation: str
    next_steps: list[str] = Field(default_factory=list)
    sos: dict[str, Any] | None = None
    created_at: datetime
