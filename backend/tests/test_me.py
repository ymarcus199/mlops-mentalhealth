"""Tests for user profile, data export, and account/data deletion."""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_me_unauthorized(client: AsyncClient) -> None:
    """Accessing /me without a token returns 401 Unauthorized."""
    res = await client.get("/api/me")
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_get_me_success(client: AsyncClient, registered_user: dict[str, str]) -> None:
    """Accessing /me with valid token returns user profile."""
    res = await client.get("/api/me", headers=registered_user["headers"])
    assert res.status_code == 200
    data = res.json()
    assert data["id"] == registered_user["user_id"]
    assert data["email"] == registered_user["email"]
    assert data["language"] == "en"


@pytest.mark.asyncio
async def test_patch_me(client: AsyncClient, registered_user: dict[str, str]) -> None:
    """Updating language and consent updates the profile."""
    res = await client.patch(
        "/api/me",
        headers=registered_user["headers"],
        json={"language": "hi", "consent_at": "2026-11-10T12:00:00Z"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["language"] == "hi"
    assert data["consent_at"] is not None


@pytest.mark.asyncio
async def test_export_my_data(
    client: AsyncClient,
    registered_user: dict[str, str],
    second_user: dict[str, str],
) -> None:
    """Export returns decrypted data for authenticated user only."""
    # 1. Create a mood entry for registered_user
    await client.post(
        "/api/mood",
        headers=registered_user["headers"],
        json={"score": 4, "emotion_tags": ["calm"], "note": "Secret note 1"},
    )

    # 2. Create a journal entry for registered_user
    await client.post(
        "/api/journal",
        headers=registered_user["headers"],
        json={"title": "Private Journal", "content": "My private decrypted thought"},
    )

    # 3. Create a journal entry for second_user (should NOT appear in registered_user's export)
    await client.post(
        "/api/journal",
        headers=second_user["headers"],
        json={"title": "User2 Journal", "content": "User 2 thoughts"},
    )

    # 4. Request export
    res = await client.get("/api/me/export", headers=registered_user["headers"])
    assert res.status_code == 200
    export_data = res.json()

    assert export_data["user"]["id"] == registered_user["user_id"]
    assert len(export_data["mood_entries"]) == 1
    assert export_data["mood_entries"][0]["note"] == "Secret note 1"

    assert len(export_data["journal_entries"]) == 1
    assert export_data["journal_entries"][0]["content"] == "My private decrypted thought"
    # Ensure second user's data is NOT present
    for j in export_data["journal_entries"]:
        assert j["content"] != "User 2 thoughts"


@pytest.mark.asyncio
async def test_delete_my_data_leaves_zero_rows_in_db(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """DELETE /me/data leaves literally zero rows across all user data tables in the database."""
    from sqlalchemy import text

    from tests.conftest import test_engine

    uid = registered_user["user_id"]
    headers = registered_user["headers"]

    # 1. Create rows across all data types
    await client.post(
        "/api/mood", headers=headers, json={"score": 3, "emotion_tags": [], "note": "Mood note"}
    )
    await client.post(
        "/api/journal", headers=headers, json={"title": "Title", "content": "Journal content"}
    )
    await client.post("/api/chat/message", headers=headers, json={"content": "Chat content"})
    await client.post(
        "/api/screening/phq9", headers=headers, json={"answers": [1, 1, 1, 1, 1, 1, 1, 1, 1]}
    )

    # Verify rows exist before deletion
    async with test_engine.connect() as conn:
        assert (
            await conn.execute(text(f"SELECT COUNT(*) FROM mood_entries WHERE user_id='{uid}'"))
        ).scalar() == 1
        assert (
            await conn.execute(text(f"SELECT COUNT(*) FROM journal_entries WHERE user_id='{uid}'"))
        ).scalar() == 1
        assert (
            await conn.execute(text(f"SELECT COUNT(*) FROM chat_sessions WHERE user_id='{uid}'"))
        ).scalar() == 1
        assert (await conn.execute(text("SELECT COUNT(*) FROM chat_messages"))).scalar() >= 2
        assert (
            await conn.execute(
                text(f"SELECT COUNT(*) FROM screening_results WHERE user_id='{uid}'")
            )
        ).scalar() == 1

    # 2. Execute DELETE /me/data
    del_res = await client.delete("/api/me/data", headers=headers)
    assert del_res.status_code == 200

    # 3. Verify zero rows remain for user across all data tables directly in the database
    async with test_engine.connect() as conn:
        mood_cnt = (
            await conn.execute(text(f"SELECT COUNT(*) FROM mood_entries WHERE user_id='{uid}'"))
        ).scalar()
        journal_cnt = (
            await conn.execute(text(f"SELECT COUNT(*) FROM journal_entries WHERE user_id='{uid}'"))
        ).scalar()
        chat_sess_cnt = (
            await conn.execute(text(f"SELECT COUNT(*) FROM chat_sessions WHERE user_id='{uid}'"))
        ).scalar()
        chat_msg_cnt = (await conn.execute(text("SELECT COUNT(*) FROM chat_messages"))).scalar()
        screening_cnt = (
            await conn.execute(
                text(f"SELECT COUNT(*) FROM screening_results WHERE user_id='{uid}'")
            )
        ).scalar()
        user_cnt = (
            await conn.execute(text(f"SELECT COUNT(*) FROM users WHERE id='{uid}'"))
        ).scalar()

        assert mood_cnt == 0, f"Expected 0 mood entries, found {mood_cnt}"
        assert journal_cnt == 0, f"Expected 0 journal entries, found {journal_cnt}"
        assert chat_sess_cnt == 0, f"Expected 0 chat sessions, found {chat_sess_cnt}"
        assert chat_msg_cnt == 0, f"Expected 0 chat messages, found {chat_msg_cnt}"
        assert screening_cnt == 0, f"Expected 0 screening results, found {screening_cnt}"
        # Account itself must still exist
        assert user_cnt == 1, "User account should remain intact after DELETE /me/data"


@pytest.mark.asyncio
async def test_delete_my_account_leaves_zero_rows_including_user(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """DELETE /me permanently removes the account and leaves zero rows for that user in all tables."""
    from sqlalchemy import text

    from tests.conftest import test_engine

    uid = registered_user["user_id"]
    headers = registered_user["headers"]

    # 1. Create rows across all data types
    await client.post("/api/mood", headers=headers, json={"score": 5, "emotion_tags": ["happy"]})
    await client.post("/api/journal", headers=headers, json={"title": "J", "content": "Text"})
    await client.post("/api/chat/message", headers=headers, json={"content": "Hello"})
    await client.post(
        "/api/screening/gad7", headers=headers, json={"answers": [0, 0, 0, 0, 0, 0, 0]}
    )

    # 2. Execute DELETE /me
    del_res = await client.delete("/api/me", headers=headers)
    assert del_res.status_code == 200

    # 3. Direct DB verification: zero rows for this user in ANY table
    async with test_engine.connect() as conn:
        assert (
            await conn.execute(text(f"SELECT COUNT(*) FROM users WHERE id='{uid}'"))
        ).scalar() == 0
        assert (
            await conn.execute(text(f"SELECT COUNT(*) FROM mood_entries WHERE user_id='{uid}'"))
        ).scalar() == 0
        assert (
            await conn.execute(text(f"SELECT COUNT(*) FROM journal_entries WHERE user_id='{uid}'"))
        ).scalar() == 0
        assert (
            await conn.execute(text(f"SELECT COUNT(*) FROM chat_sessions WHERE user_id='{uid}'"))
        ).scalar() == 0
        assert (
            await conn.execute(
                text(f"SELECT COUNT(*) FROM screening_results WHERE user_id='{uid}'")
            )
        ).scalar() == 0
