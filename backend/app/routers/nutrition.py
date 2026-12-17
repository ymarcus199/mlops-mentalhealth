"""Mood-based nutrition & food recovery tracker router."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_user, get_db
from app.models.nutrition import NutritionLog
from app.models.user import User
from app.schemas.nutrition import (
    NutritionFoodItem,
    NutritionLogCreate,
    NutritionLogCreateResponse,
    NutritionLogRead,
    NutritionLogsListResponse,
    NutritionRecommendationsResponse,
)
from app.services.encryption import decrypt_field, encrypt_field
from app.services.nutrition import (
    build_logs_summary_message,
    build_recovery_feedback,
    get_nutrition_recommendations,
    normalize_lang,
)

router = APIRouter(prefix="/wellness/nutrition", tags=["nutrition"])


def _to_local_date(dt: datetime, tz_offset_minutes: int) -> datetime.date:
    """Convert a DB datetime (naive UTC or tz-aware) to the user's local date.

    JavaScript Date.getTimezoneOffset() returns (UTC - Local) in minutes
    (e.g., -330 for IST UTC+05:30), so local_time = utc_time - offset.
    """
    dt_utc = (
        dt.replace(tzinfo=timezone.utc)
        if dt.tzinfo is None
        else dt.astimezone(timezone.utc)
    )
    local_dt = dt_utc - timedelta(minutes=tz_offset_minutes)
    return local_dt.date()


def _is_today_local(dt: datetime, now_utc: datetime, tz_offset_minutes: int = 0) -> bool:
    return _to_local_date(dt, tz_offset_minutes) == _to_local_date(now_utc, tz_offset_minutes)


@router.get("", response_model=NutritionRecommendationsResponse)
async def get_nutrition_guidance(
    mood: str = Query(default="stressed"),
    lang: str = Query(default="en"),
) -> NutritionRecommendationsResponse:
    """Return mood-matched nutritious food recommendations and wellness disclaimer."""
    rec = get_nutrition_recommendations(mood=mood, lang=lang)
    return NutritionRecommendationsResponse(
        mood=rec["mood"],
        mood_label=rec["mood_label"],
        lang=rec["lang"],
        items=[NutritionFoodItem(**item) for item in rec["items"]],
        disclaimer=rec["disclaimer"],
    )


@router.post(
    "/log",
    response_model=NutritionLogCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def log_nutrition_intake(
    payload: NutritionLogCreate,
    tz_offset_minutes: int = Query(default=0, ge=-840, le=840),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> NutritionLogCreateResponse:
    """Record a consumed mood-supporting food and return encouraging recovery feedback."""
    lang = normalize_lang(payload.lang or current_user.language)
    effective_offset = (
        payload.tz_offset_minutes
        if payload.tz_offset_minutes is not None
        else tz_offset_minutes
    )
    benefit_summary, recovery_feedback = build_recovery_feedback(
        food_id=payload.food_id,
        food_name=payload.food_name,
        category=payload.category,
        mood_context=payload.mood_context,
        lang=lang,
    )

    clean_note = payload.note.strip() if payload.note and payload.note.strip() else None
    encrypted_note = encrypt_field(clean_note) if clean_note else None
    now = datetime.now(timezone.utc)

    entry = NutritionLog(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        food_id=payload.food_id,
        food_name=payload.food_name,
        category=payload.category,
        mood_context=payload.mood_context,
        benefit_summary=benefit_summary,
        note=encrypted_note,
        created_at=now,
    )
    db.add(entry)
    await db.flush()

    # Compute today's count using the user's local date
    stmt = select(NutritionLog).where(NutritionLog.user_id == current_user.id)
    result = await db.execute(stmt)
    user_logs = result.scalars().all()
    today_count = sum(
        1 for item in user_logs if _is_today_local(item.created_at, now, effective_offset)
    )

    return NutritionLogCreateResponse(
        id=entry.id,
        food_id=entry.food_id,
        food_name=entry.food_name,
        category=entry.category,
        mood_context=entry.mood_context,
        benefit_summary=entry.benefit_summary,
        note=clean_note,
        created_at=entry.created_at,
        recovery_feedback=recovery_feedback,
        today_count=today_count,
    )


@router.get("/logs", response_model=NutritionLogsListResponse)
async def list_nutrition_logs(
    lang: str = Query(default="en"),
    tz_offset_minutes: int = Query(default=0, ge=-840, le=840),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> NutritionLogsListResponse:
    """Return the authenticated user's logged foods newest-first, plus daily summary."""
    norm_lang = normalize_lang(lang or current_user.language)
    stmt = (
        select(NutritionLog)
        .where(NutritionLog.user_id == current_user.id)
        .order_by(NutritionLog.created_at.desc())
    )
    result = await db.execute(stmt)
    rows = result.scalars().all()

    now = datetime.now(timezone.utc)
    logs: list[NutritionLogRead] = []
    today_names: list[str] = []

    for row in rows:
        decrypted_note = decrypt_field(row.note) if row.note else None
        if _is_today_local(row.created_at, now, tz_offset_minutes):
            today_names.append(row.food_name)
        logs.append(
            NutritionLogRead(
                id=row.id,
                food_id=row.food_id,
                food_name=row.food_name,
                category=row.category,
                mood_context=row.mood_context,
                benefit_summary=row.benefit_summary,
                note=decrypted_note,
                created_at=row.created_at,
            )
        )

    today_count = len(today_names)
    total_count = len(logs)
    summary_message = build_logs_summary_message(
        today_count=today_count,
        total_count=total_count,
        today_food_names=today_names,
        lang=norm_lang,
    )

    return NutritionLogsListResponse(
        logs=logs,
        today_count=today_count,
        total_count=total_count,
        summary_message=summary_message,
    )


@router.delete("/logs/{log_id}", status_code=status.HTTP_200_OK)
async def delete_nutrition_log(
    log_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Delete a nutrition log entry belonging to the authenticated user."""
    stmt = select(NutritionLog).where(
        NutritionLog.id == log_id,
        NutritionLog.user_id == current_user.id,
    )
    result = await db.execute(stmt)
    entry = result.scalar_one_or_none()
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nutrition log entry not found.",
        )

    await db.execute(
        delete(NutritionLog).where(
            NutritionLog.id == log_id,
            NutritionLog.user_id == current_user.id,
        )
    )
    await db.flush()
    return {"message": "Nutrition log entry deleted successfully."}
