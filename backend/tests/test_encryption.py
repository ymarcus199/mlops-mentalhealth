"""Tests verifying field-level encryption at rest in the database."""

from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy import text

from tests.conftest import test_engine


@pytest.mark.asyncio
async def test_encryption_at_rest_in_db(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """Verify that mood notes, journal content, and chat messages are encrypted at rest."""
    secret_note = "Deep private mood thought 98765"
    secret_journal = "My highly private personal reflection 12345"
    secret_chat = "I am feeling vulnerable and overwhelmed 54321"

    # 1. Create records via API
    await client.post(
        "/api/mood",
        headers=registered_user["headers"],
        json={"score": 2, "emotion_tags": ["sad"], "note": secret_note},
    )
    await client.post(
        "/api/journal",
        headers=registered_user["headers"],
        json={"title": "Encrypted Test", "content": secret_journal},
    )
    await client.post(
        "/api/chat/message",
        headers=registered_user["headers"],
        json={"content": secret_chat},
    )

    # 2. Query raw database directly using engine
    async with test_engine.connect() as conn:
        # Check mood note
        mood_row = (await conn.execute(text("SELECT note FROM mood_entries LIMIT 1"))).fetchone()
        assert mood_row is not None
        raw_mood_note = mood_row[0]
        assert raw_mood_note.startswith("gAAAAA"), "Mood note must be encrypted with Fernet"
        assert secret_note not in raw_mood_note, "Plaintext must not appear in raw database row"

        # Check journal content
        journal_row = (
            await conn.execute(text("SELECT content FROM journal_entries LIMIT 1"))
        ).fetchone()
        assert journal_row is not None
        raw_journal_content = journal_row[0]
        assert raw_journal_content.startswith("gAAAAA"), (
            "Journal content must be encrypted with Fernet"
        )
        assert secret_journal not in raw_journal_content, (
            "Plaintext must not appear in raw database row"
        )

        # Check chat message content
        chat_row = (
            await conn.execute(text("SELECT content FROM chat_messages WHERE role='user' LIMIT 1"))
        ).fetchone()
        assert chat_row is not None
        raw_chat_content = chat_row[0]
        assert raw_chat_content.startswith("gAAAAA"), "Chat message must be encrypted with Fernet"
        assert secret_chat not in raw_chat_content, "Plaintext must not appear in raw database row"
