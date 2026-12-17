"""Pydantic schemas for the Mood-Based Nutrition & Food Recovery Tracker."""

from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field, field_serializer, field_validator

ALLOWED_CATEGORIES: tuple[str, ...] = (
    "Fruit",
    "Vegetable",
    "Nuts & Seeds",
    "Whole Grain",
    "Dairy/Probiotic",
    "Drink",
    "Snack",
    "Fruit/Vegetable",
)

ALLOWED_MOOD_CONTEXTS: tuple[str, ...] = (
    "stressed",
    "low",
    "anxious",
    "tired",
    "general",
)


class NutritionFoodItem(BaseModel):
    """A curated mood-supporting food recommendation."""

    id: str
    name: str
    category: str
    category_label: str
    nutrients: str
    benefit: str
    student_tip: str
    mood: str
    emoji: str


class NutritionRecommendationsResponse(BaseModel):
    """Localized nutrition recommendations and wellness disclaimer."""

    mood: str
    mood_label: str
    lang: str
    items: list[NutritionFoodItem]
    disclaimer: str


class NutritionLogCreate(BaseModel):
    """Request payload for logging a consumed food."""

    food_id: str | None = Field(default=None, max_length=64)
    food_name: str = Field(..., min_length=1, max_length=160)
    category: str = Field(..., min_length=1, max_length=64)
    mood_context: str = Field(default="general", max_length=32)
    note: str | None = Field(default=None, max_length=500)
    lang: str = Field(default="en", max_length=5)
    tz_offset_minutes: int | None = Field(default=None, ge=-840, le=840)

    @field_validator("food_name")
    @classmethod
    def validate_food_name(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("food_name cannot be blank.")
        return cleaned

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        cleaned = v.strip()
        alias_map = {
            "fruit": "Fruit",
            "vegetable": "Vegetable",
            "nuts": "Nuts & Seeds",
            "seeds": "Nuts & Seeds",
            "nuts & seeds": "Nuts & Seeds",
            "whole grain": "Whole Grain",
            "dairy/probiotic": "Dairy/Probiotic",
            "dairy": "Dairy/Probiotic",
            "probiotic": "Dairy/Probiotic",
            "drink": "Drink",
            "snack": "Snack",
            "fruit/vegetable": "Fruit/Vegetable",
        }
        normalized = alias_map.get(cleaned.lower())
        if normalized is None:
            raise ValueError(
                f"Unsupported category '{cleaned}'. Allowed: {', '.join(ALLOWED_CATEGORIES)}"
            )
        return normalized

    @field_validator("mood_context")
    @classmethod
    def validate_mood_context(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if cleaned not in ALLOWED_MOOD_CONTEXTS:
            raise ValueError(
                f"Unsupported mood_context '{cleaned}'. Allowed: {', '.join(ALLOWED_MOOD_CONTEXTS)}"
            )
        return cleaned


class NutritionLogRead(BaseModel):
    """A saved nutrition log entry (with decrypted note)."""

    id: str
    food_id: str | None = None
    food_name: str
    category: str
    mood_context: str
    benefit_summary: str
    note: str | None = None
    created_at: datetime

    @field_serializer("created_at")
    def serialize_created_at(self, dt: datetime) -> str:
        """Ensure created_at always serializes as an explicit UTC ISO-8601 string with 'Z'."""
        utc_dt = (
            dt.replace(tzinfo=timezone.utc)
            if dt.tzinfo is None
            else dt.astimezone(timezone.utc)
        )
        return utc_dt.isoformat().replace("+00:00", "Z")


class NutritionLogCreateResponse(NutritionLogRead):
    """Saved nutrition log entry plus encouraging recovery feedback and today's count."""

    recovery_feedback: str
    today_count: int


class NutritionLogsListResponse(BaseModel):
    """User's nutrition food recovery log history and summary."""

    logs: list[NutritionLogRead]
    today_count: int
    total_count: int
    summary_message: str
