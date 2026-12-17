"""Current user router: profile, update, export, and hard data deletion."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_user, get_db
from app.models.chat import ChatMessage, ChatSession
from app.models.journal import JournalEntry
from app.models.mood import MoodEntry
from app.models.nutrition import NutritionLog
from app.models.screening import ScreeningResult
from app.models.user import User
from app.schemas.user import UserRead, UserUpdate
from app.services.encryption import decrypt_field

router = APIRouter(prefix="/me", tags=["me"])


@router.get("", response_model=UserRead)
async def get_my_profile(current_user: User = Depends(get_current_user)) -> UserRead:
    """Return the authenticated user's profile."""
    return UserRead(
        id=current_user.id,
        email=current_user.email,
        is_guest=current_user.is_guest,
        language=current_user.language,
        consent_at=current_user.consent_at,
        created_at=current_user.created_at,
    )


@router.patch("", response_model=UserRead)
async def update_my_profile(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserRead:
    """Update profile preferences (language, consent timestamp)."""
    if payload.language is not None:
        current_user.language = payload.language
    if payload.consent_at is not None:
        current_user.consent_at = payload.consent_at

    await db.flush()
    return UserRead(
        id=current_user.id,
        email=current_user.email,
        is_guest=current_user.is_guest,
        language=current_user.language,
        consent_at=current_user.consent_at,
        created_at=current_user.created_at,
    )


@router.get("/export")
async def export_my_data(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Export complete decrypted user data as JSON."""
    # 1. User details
    user_info = {
        "id": current_user.id,
        "email": current_user.email,
        "is_guest": current_user.is_guest,
        "language": current_user.language,
        "consent_at": current_user.consent_at.isoformat() if current_user.consent_at else None,
        "created_at": current_user.created_at.isoformat(),
    }

    # 2. Mood entries
    mood_stmt = (
        select(MoodEntry)
        .where(MoodEntry.user_id == current_user.id)
        .order_by(MoodEntry.created_at.desc())
    )
    mood_res = await db.execute(mood_stmt)
    mood_list = []
    for m in mood_res.scalars():
        decrypted_note = decrypt_field(m.note) if m.note else None
        mood_list.append(
            {
                "id": m.id,
                "score": m.score,
                "emotion_tags": json.loads(m.emotion_tags) if m.emotion_tags else [],
                "note": decrypted_note,
                "source": m.source,
                "created_at": m.created_at.isoformat(),
            }
        )

    # 3. Journal entries
    journal_stmt = (
        select(JournalEntry)
        .where(JournalEntry.user_id == current_user.id)
        .order_by(JournalEntry.created_at.desc())
    )
    journal_res = await db.execute(journal_stmt)
    journal_list = []
    for j in journal_res.scalars():
        decrypted_content = decrypt_field(j.content) if j.content else ""
        journal_list.append(
            {
                "id": j.id,
                "title": j.title,
                "content": decrypted_content,
                "created_at": j.created_at.isoformat(),
            }
        )

    # 4. Chat history
    session_stmt = (
        select(ChatSession)
        .where(ChatSession.user_id == current_user.id)
        .order_by(ChatSession.created_at.desc())
    )
    session_res = await db.execute(session_stmt)
    sessions = session_res.scalars().all()
    session_ids = [s.id for s in sessions]

    chat_data = []
    if session_ids:
        msg_stmt = (
            select(ChatMessage)
            .where(ChatMessage.session_id.in_(session_ids))
            .order_by(ChatMessage.created_at.asc())
        )
        msg_res = await db.execute(msg_stmt)
        messages_by_session: dict[str, list[dict]] = {sid: [] for sid in session_ids}
        for msg in msg_res.scalars():
            decrypted_msg = decrypt_field(msg.content) if msg.content else ""
            messages_by_session[msg.session_id].append(
                {
                    "id": msg.id,
                    "role": msg.role,
                    "content": decrypted_msg,
                    "language": msg.language,
                    "distress_level": msg.distress_level,
                    "emotions": json.loads(msg.emotions) if msg.emotions else [],
                    "crisis_flag": msg.crisis_flag,
                    "created_at": msg.created_at.isoformat(),
                }
            )
        for s in sessions:
            chat_data.append(
                {
                    "session_id": s.id,
                    "created_at": s.created_at.isoformat(),
                    "messages": messages_by_session.get(s.id, []),
                }
            )

    # 5. Screening results
    screening_stmt = (
        select(ScreeningResult)
        .where(ScreeningResult.user_id == current_user.id)
        .order_by(ScreeningResult.created_at.desc())
    )
    screening_res = await db.execute(screening_stmt)
    screening_list = []
    for scr in screening_res.scalars():
        screening_list.append(
            {
                "id": scr.id,
                "type": scr.type,
                "answers": json.loads(scr.answers) if scr.answers else [],
                "total": scr.total,
                "severity_label": scr.severity_label,
                "item9_flag": scr.item9_flag,
                "created_at": scr.created_at.isoformat(),
            }
        )

    # 6. Nutrition logs
    nutrition_stmt = (
        select(NutritionLog)
        .where(NutritionLog.user_id == current_user.id)
        .order_by(NutritionLog.created_at.desc())
    )
    nutrition_res = await db.execute(nutrition_stmt)
    nutrition_list = []
    for n in nutrition_res.scalars():
        decrypted_note = decrypt_field(n.note) if n.note else None
        from datetime import timezone as _tz
        n_utc = (
            n.created_at.replace(tzinfo=_tz.utc)
            if n.created_at.tzinfo is None
            else n.created_at.astimezone(_tz.utc)
        )
        nutrition_list.append(
            {
                "id": n.id,
                "food_id": n.food_id,
                "food_name": n.food_name,
                "category": n.category,
                "mood_context": n.mood_context,
                "benefit_summary": n.benefit_summary,
                "note": decrypted_note,
                "created_at": n_utc.isoformat().replace("+00:00", "Z"),
            }
        )

    return {
        "user": user_info,
        "mood_entries": mood_list,
        "journal_entries": journal_list,
        "chat_sessions": chat_data,
        "screening_results": screening_list,
        "nutrition_logs": nutrition_list,
    }


@router.delete("/data", status_code=status.HTTP_200_OK)
async def delete_my_data(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Hard-delete all user mood, journal, chat, and screening data while keeping the account."""
    # Find all sessions to delete their messages
    session_stmt = select(ChatSession.id).where(ChatSession.user_id == current_user.id)
    session_res = await db.execute(session_stmt)
    session_ids = [row[0] for row in session_res.fetchall()]

    if session_ids:
        await db.execute(delete(ChatMessage).where(ChatMessage.session_id.in_(session_ids)))
        await db.execute(delete(ChatSession).where(ChatSession.id.in_(session_ids)))

    await db.execute(delete(MoodEntry).where(MoodEntry.user_id == current_user.id))
    await db.execute(delete(JournalEntry).where(JournalEntry.user_id == current_user.id))
    await db.execute(delete(ScreeningResult).where(ScreeningResult.user_id == current_user.id))
    await db.execute(delete(NutritionLog).where(NutritionLog.user_id == current_user.id))

    await db.flush()
    return {"message": "All user data has been permanently deleted."}


@router.delete("", status_code=status.HTTP_200_OK)
async def delete_my_account(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Permanently delete user account and all associated data."""
    # Delete child entries explicitly first to guarantee zero orphaned rows on SQLite
    session_stmt = select(ChatSession.id).where(ChatSession.user_id == current_user.id)
    session_res = await db.execute(session_stmt)
    session_ids = [row[0] for row in session_res.fetchall()]

    if session_ids:
        await db.execute(delete(ChatMessage).where(ChatMessage.session_id.in_(session_ids)))
        await db.execute(delete(ChatSession).where(ChatSession.id.in_(session_ids)))

    await db.execute(delete(MoodEntry).where(MoodEntry.user_id == current_user.id))
    await db.execute(delete(JournalEntry).where(JournalEntry.user_id == current_user.id))
    await db.execute(delete(ScreeningResult).where(ScreeningResult.user_id == current_user.id))
    await db.execute(delete(NutritionLog).where(NutritionLog.user_id == current_user.id))
    await db.execute(delete(User).where(User.id == current_user.id))

    await db.flush()
    return {"message": "User account and all associated records permanently deleted."}
