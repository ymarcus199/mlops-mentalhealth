"""Tests for private journal entry CRUD and user isolation."""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_journal_crud_happy_path(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """Test creating, reading, and deleting private journal thoughts."""
    # 1. Create
    res = await client.post(
        "/api/journal",
        headers=registered_user["headers"],
        json={"title": "Reflections", "content": "Today felt lighter than yesterday."},
    )
    assert res.status_code == 201
    entry = res.json()
    entry_id = entry["id"]
    assert entry["title"] == "Reflections"
    assert entry["content"] == "Today felt lighter than yesterday."

    # 2. List
    list_res = await client.get("/api/journal", headers=registered_user["headers"])
    assert list_res.status_code == 200
    items = list_res.json()
    assert len(items) == 1
    assert items[0]["id"] == entry_id
    assert items[0]["content"] == "Today felt lighter than yesterday."

    # 3. Delete
    del_res = await client.delete(f"/api/journal/{entry_id}", headers=registered_user["headers"])
    assert del_res.status_code == 200

    # 4. Verify empty
    list_after = await client.get("/api/journal", headers=registered_user["headers"])
    assert len(list_after.json()) == 0


@pytest.mark.asyncio
async def test_journal_validation_error(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """Empty content fails validation."""
    res = await client.post(
        "/api/journal",
        headers=registered_user["headers"],
        json={"title": "Empty", "content": ""},
    )
    assert res.status_code == 422


@pytest.mark.asyncio
async def test_journal_user_isolation(
    client: AsyncClient,
    registered_user: dict[str, str],
    second_user: dict[str, str],
) -> None:
    """User B cannot view or delete User A's journal entries."""
    # User A creates entry
    res = await client.post(
        "/api/journal",
        headers=registered_user["headers"],
        json={"title": "User A secret thoughts", "content": "Sensitive private entry"},
    )
    assert res.status_code == 201
    entry_a_id = res.json()["id"]

    # User B list: empty
    list_b = await client.get("/api/journal", headers=second_user["headers"])
    assert list_b.status_code == 200
    assert len(list_b.json()) == 0

    # User B delete attempt: 404
    del_b = await client.delete(f"/api/journal/{entry_a_id}", headers=second_user["headers"])
    assert del_b.status_code == 404
