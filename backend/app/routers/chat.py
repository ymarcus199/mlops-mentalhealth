"""Chat router: session management, message history, and message handling."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Request, status
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.deps import get_current_user, get_db
from app.models.chat import ChatMessage, ChatSession
from app.models.user import User
from app.schemas.chat import ChatMessageCreate, ChatMessageRead, ChatResponse
from app.services.companion import handle_chat_turn
from app.services.encryption import decrypt_field

settings = get_settings()
limiter = Limiter(key_func=get_remote_address)
router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/message", response_model=ChatResponse)
@limiter.limit(settings.rate_limit_chat)
async def send_chat_message(
    request: Request,
    payload: ChatMessageCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ChatResponse:
    """Send a chat message and receive a companion response orchestrated via companion.py."""
    return await handle_chat_turn(
        session_id=payload.session_id,
        content=payload.content,
        current_user=current_user,
        db=db,
    )


@router.get("/history", response_model=list[ChatMessageRead])
async def get_chat_history(
    session_id: str | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ChatMessageRead]:
    """Retrieve decrypted chat message history for the user's sessions."""
    sess_stmt = select(ChatSession.id).where(ChatSession.user_id == current_user.id)
    if session_id:
        sess_stmt = sess_stmt.where(ChatSession.id == session_id)
    sess_res = await db.execute(sess_stmt)
    session_ids = [row[0] for row in sess_res.fetchall()]

    if not session_ids:
        return []

    msg_stmt = (
        select(ChatMessage)
        .where(ChatMessage.session_id.in_(session_ids))
        .order_by(ChatMessage.created_at.asc())
    )
    msg_res = await db.execute(msg_stmt)
    messages = msg_res.scalars().all()

    items = []
    for msg in messages:
        decrypted_text = decrypt_field(msg.content)
        tags = json.loads(msg.emotions) if msg.emotions else []
        items.append(
            ChatMessageRead(
                id=msg.id,
                session_id=msg.session_id,
                role=msg.role,
                content=decrypted_text,
                language=msg.language,
                distress_level=msg.distress_level,
                emotions=tags,
                crisis_flag=msg.crisis_flag,
                created_at=msg.created_at,
            )
        )
    return items


@router.delete("/history", status_code=status.HTTP_200_OK)
async def clear_chat_history(
    session_id: str | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Permanently delete chat history for a session or all sessions."""
    sess_stmt = select(ChatSession.id).where(ChatSession.user_id == current_user.id)
    if session_id:
        sess_stmt = sess_stmt.where(ChatSession.id == session_id)
    sess_res = await db.execute(sess_stmt)
    session_ids = [row[0] for row in sess_res.fetchall()]

    if session_ids:
        await db.execute(delete(ChatMessage).where(ChatMessage.session_id.in_(session_ids)))
        await db.execute(delete(ChatSession).where(ChatSession.id.in_(session_ids)))
        await db.flush()

    return {"message": "Chat history deleted successfully."}
