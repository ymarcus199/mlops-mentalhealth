"""Mood tracking router: create, list, summary, and delete."""

from __future__ import annotations

import json
import uuid
from collections import defaultdict
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_user, get_db
from app.models.mood import MoodEntry
from app.models.user import User
from app.schemas.mood import MoodCreate, MoodRead, MoodSummary
from app.services.encryption import decrypt_field, encrypt_field

router = APIRouter(prefix="/mood", tags=["mood"])


@router.post("", response_model=MoodRead, status_code=status.HTTP_201_CREATED)
async def create_mood_entry(
    payload: MoodCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MoodRead:
    """Log a new mood entry with encrypted note."""
    encrypted_note = encrypt_field(payload.note) if payload.note else None
    entry_id = str(uuid.uuid4())
    now = datetime.now(UTC)

    entry = MoodEntry(
        id=entry_id,
        user_id=current_user.id,
        score=payload.score,
        emotion_tags=json.dumps(payload.emotion_tags),
        note=encrypted_note,
        source=payload.source,
        created_at=now,
    )
    db.add(entry)
    await db.flush()

    return MoodRead(
        id=entry.id,
        score=entry.score,
        emotion_tags=payload.emotion_tags,
        note=payload.note,
        source=entry.source,
        created_at=entry.created_at,
    )


@router.get("", response_model=list[MoodRead])
async def list_mood_entries(
    from_date: datetime | None = Query(None, alias="from"),
    to_date: datetime | None = Query(None, alias="to"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[MoodRead]:
    """Retrieve mood history for the authenticated user, optionally filtered by date."""
    query = select(MoodEntry).where(MoodEntry.user_id == current_user.id)

    if from_date is not None:
        query = query.where(MoodEntry.created_at >= from_date)
    if to_date is not None:
        query = query.where(MoodEntry.created_at <= to_date)

    query = query.order_by(MoodEntry.created_at.desc())
    result = await db.execute(query)
    entries = result.scalars().all()

    items = []
    for entry in entries:
        tags = json.loads(entry.emotion_tags) if entry.emotion_tags else []
        decrypted_note = decrypt_field(entry.note) if entry.note else None
        items.append(
            MoodRead(
                id=entry.id,
                score=entry.score,
                emotion_tags=tags,
                note=decrypted_note,
                source=entry.source,
                created_at=entry.created_at,
            )
        )
    return items


@router.get("/summary", response_model=MoodSummary)
async def get_mood_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MoodSummary:
    """Calculate mood statistics, streaks, trends, and helpful insights."""
    query = (
        select(MoodEntry)
        .where(MoodEntry.user_id == current_user.id)
        .order_by(MoodEntry.created_at.asc())
    )
    result = await db.execute(query)
    entries = result.scalars().all()

    if not entries:
        return MoodSummary(
            weekly_average=None,
            total_entries=0,
            best_day=None,
            worst_day=None,
            trend=None,
            current_streak=0,
            insights=["Start logging your mood to see trends and helpful insights!"],
        )

    now = datetime.now(UTC)
    one_week_ago = now - timedelta(days=7)
    two_weeks_ago = now - timedelta(days=14)

    def _as_utc(dt: datetime) -> datetime:
        return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)

    past_week_scores = [e.score for e in entries if _as_utc(e.created_at) >= one_week_ago]
    weekly_average = (
        round(sum(past_week_scores) / len(past_week_scores), 2)
        if past_week_scores
        else round(sum(e.score for e in entries) / len(entries), 2)
    )

    # Best & worst day of week
    day_scores: dict[str, list[int]] = defaultdict(list)
    day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    for e in entries:
        day_name = day_names[_as_utc(e.created_at).weekday()]
        day_scores[day_name].append(e.score)

    day_averages = {day: sum(scores) / len(scores) for day, scores in day_scores.items()}
    best_day = max(day_averages, key=lambda d: day_averages[d]) if day_averages else None
    worst_day = min(day_averages, key=lambda d: day_averages[d]) if day_averages else None

    # Trend calculation (comparing last 7 days vs previous 7 days)
    prev_week_scores = [
        e.score for e in entries if two_weeks_ago <= _as_utc(e.created_at) < one_week_ago
    ]
    trend = "stable"
    if past_week_scores and prev_week_scores:
        curr_avg = sum(past_week_scores) / len(past_week_scores)
        prev_avg = sum(prev_week_scores) / len(prev_week_scores)
        if curr_avg - prev_avg > 0.4:
            trend = "up"
        elif prev_avg - curr_avg > 0.4:
            trend = "down"
        else:
            trend = "stable"
    elif len(entries) >= 2:
        first_half = [e.score for e in entries[: len(entries) // 2]]
        second_half = [e.score for e in entries[len(entries) // 2 :]]
        if sum(second_half) / len(second_half) > sum(first_half) / len(first_half) + 0.3:
            trend = "up"
        elif sum(first_half) / len(first_half) > sum(second_half) / len(second_half) + 0.3:
            trend = "down"

    # Streak calculation
    unique_dates = {_as_utc(e.created_at).date() for e in entries}
    today = now.date()
    yesterday = today - timedelta(days=1)

    streak = 0
    check_date = today if today in unique_dates else yesterday
    while check_date in unique_dates:
        streak += 1
        check_date -= timedelta(days=1)

    # Insights
    insights = []
    if streak >= 3:
        insights.append(f"Great job! You have logged your mood for {streak} days in a row.")
    if weekly_average is not None and weekly_average < 2.5:
        insights.append(
            "Your mood has been on the lower side recently. Remember that it's okay to reach out for support or practice gentle self-care."
        )
    elif weekly_average is not None and weekly_average >= 4.0:
        insights.append(
            "You have had positive energy lately! Keep up what is working well for you."
        )
    if best_day:
        insights.append(f"Your mood tends to be highest on {best_day}s.")

    if not insights:
        insights.append("Consistent check-ins help identify patterns in your daily well-being.")

    return MoodSummary(
        weekly_average=weekly_average,
        total_entries=len(entries),
        best_day=best_day,
        worst_day=worst_day,
        trend=trend,
        current_streak=streak,
        insights=insights,
    )


@router.delete("/{entry_id}", status_code=status.HTTP_200_OK)
async def delete_mood_entry(
    entry_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Delete a specific mood entry."""
    query = select(MoodEntry).where(
        MoodEntry.id == entry_id,
        MoodEntry.user_id == current_user.id,
    )
    result = await db.execute(query)
    entry = result.scalar_one_or_none()
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Mood entry not found.",
        )

    await db.execute(delete(MoodEntry).where(MoodEntry.id == entry_id))
    await db.flush()
    return {"message": "Mood entry deleted successfully."}
