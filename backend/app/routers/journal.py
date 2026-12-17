"""Journal router: private, encrypted thought journaling."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_user, get_db
from app.models.journal import JournalEntry
from app.models.user import User
from app.schemas.journal import JournalCreate, JournalRead
from app.services.encryption import decrypt_field, encrypt_field

router = APIRouter(prefix="/journal", tags=["journal"])


@router.post("", response_model=JournalRead, status_code=status.HTTP_201_CREATED)
async def create_journal_entry(
    payload: JournalCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> JournalRead:
    """Create a new journal entry. Content is encrypted before storage."""
    encrypted_content = encrypt_field(payload.content)
    entry_id = str(uuid.uuid4())
    now = datetime.now(UTC)

    entry = JournalEntry(
        id=entry_id,
        user_id=current_user.id,
        title=payload.title,
        content=encrypted_content,
        created_at=now,
    )
    db.add(entry)
    await db.flush()

    return JournalRead(
        id=entry.id,
        title=entry.title,
        content=payload.content,
        created_at=entry.created_at,
    )


@router.get("", response_model=list[JournalRead])
async def list_journal_entries(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[JournalRead]:
    """Retrieve all journal entries for the authenticated user, decrypted."""
    query = (
        select(JournalEntry)
        .where(JournalEntry.user_id == current_user.id)
        .order_by(JournalEntry.created_at.desc())
    )
    result = await db.execute(query)
    entries = result.scalars().all()

    items = []
    for entry in entries:
        decrypted_text = decrypt_field(entry.content)
        items.append(
            JournalRead(
                id=entry.id,
                title=entry.title,
                content=decrypted_text,
                created_at=entry.created_at,
            )
        )
    return items


@router.delete("/{entry_id}", status_code=status.HTTP_200_OK)
async def delete_journal_entry(
    entry_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Delete a specific journal entry."""
    query = select(JournalEntry).where(
        JournalEntry.id == entry_id,
        JournalEntry.user_id == current_user.id,
    )
    result = await db.execute(query)
    entry = result.scalar_one_or_none()
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Journal entry not found.",
        )

    await db.execute(delete(JournalEntry).where(JournalEntry.id == entry_id))
    await db.flush()
    return {"message": "Journal entry deleted successfully."}
