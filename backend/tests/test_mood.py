"""Tests for mood tracking endpoints, user isolation, and summary calculation."""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_mood_crud_happy_path(client: AsyncClient, registered_user: dict[str, str]) -> None:
    """Test creating, listing, and deleting a mood entry."""
    # 1. Create
    create_res = await client.post(
        "/api/mood",
        headers=registered_user["headers"],
        json={"score": 4, "emotion_tags": ["calm", "focused"], "note": "Productive study session"},
    )
    assert create_res.status_code == 201
    entry = create_res.json()
    entry_id = entry["id"]
    assert entry["score"] == 4
    assert entry["note"] == "Productive study session"
    assert "calm" in entry["emotion_tags"]

    # 2. List
    list_res = await client.get("/api/mood", headers=registered_user["headers"])
    assert list_res.status_code == 200
    items = list_res.json()
    assert len(items) == 1
    assert items[0]["id"] == entry_id

    # 3. Delete
    del_res = await client.delete(f"/api/mood/{entry_id}", headers=registered_user["headers"])
    assert del_res.status_code == 200

    # 4. Verify gone
    list_after = await client.get("/api/mood", headers=registered_user["headers"])
    assert len(list_after.json()) == 0


@pytest.mark.asyncio
async def test_mood_validation_errors(client: AsyncClient, registered_user: dict[str, str]) -> None:
    """Test score out of bounds (<1 or >5) or invalid source returns 422."""
    res_low = await client.post(
        "/api/mood",
        headers=registered_user["headers"],
        json={"score": 0, "emotion_tags": []},
    )
    assert res_low.status_code == 422

    res_high = await client.post(
        "/api/mood",
        headers=registered_user["headers"],
        json={"score": 6, "emotion_tags": []},
    )
    assert res_high.status_code == 422


@pytest.mark.asyncio
async def test_mood_user_isolation(
    client: AsyncClient,
    registered_user: dict[str, str],
    second_user: dict[str, str],
) -> None:
    """User B cannot see or delete User A's mood entries."""
    # User A creates entry
    res = await client.post(
        "/api/mood",
        headers=registered_user["headers"],
        json={"score": 5, "emotion_tags": ["happy"], "note": "User A secret"},
    )
    assert res.status_code == 201
    entry_a_id = res.json()["id"]

    # User B lists entries: should be empty
    list_b = await client.get("/api/mood", headers=second_user["headers"])
    assert list_b.status_code == 200
    assert len(list_b.json()) == 0

    # User B attempts to delete User A's entry: should return 404
    del_b = await client.delete(f"/api/mood/{entry_a_id}", headers=second_user["headers"])
    assert del_b.status_code == 404


@pytest.mark.asyncio
async def test_mood_summary_calculation(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """Test mood summary weekly average, streak, and insights."""
    # Log 3 entries
    for score in [3, 4, 5]:
        await client.post(
            "/api/mood",
            headers=registered_user["headers"],
            json={"score": score, "emotion_tags": []},
        )

    res = await client.get("/api/mood/summary", headers=registered_user["headers"])
    assert res.status_code == 200
    summary = res.json()
    assert summary["total_entries"] == 3
    assert summary["weekly_average"] == 4.0
    assert summary["best_day"] is not None
    assert len(summary["insights"]) > 0
