"""Tests for Mood-Based Nutrition & Food Recovery Tracker endpoints."""

from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy import text

from tests.conftest import test_engine


@pytest.mark.asyncio
async def test_get_nutrition_recommendations_all_moods_and_langs(client: AsyncClient) -> None:
    """GET /api/wellness/nutrition returns localized food recommendations & disclaimer."""
    for mood in ("stressed", "low", "anxious", "tired"):
        for lang in ("en", "hi", "kn"):
            res = await client.get(f"/api/wellness/nutrition?mood={mood}&lang={lang}")
            assert res.status_code == 200
            data = res.json()
            assert data["mood"] == mood
            assert data["lang"] == lang
            assert len(data["items"]) == 4
            assert len(data["disclaimer"]) > 20
            for item in data["items"]:
                assert item["id"]
                assert item["name"]
                assert item["nutrients"]
                assert item["benefit"]
                assert item["student_tip"]


@pytest.mark.asyncio
async def test_nutrition_log_requires_auth(client: AsyncClient) -> None:
    """Logging or reading personal food logs without JWT returns 401."""
    res_post = await client.post(
        "/api/wellness/nutrition/log",
        json={
            "food_id": "low_banana",
            "food_name": "Banana",
            "category": "Fruit",
            "mood_context": "low",
        },
    )
    assert res_post.status_code == 401

    res_get = await client.get("/api/wellness/nutrition/logs")
    assert res_get.status_code == 401


@pytest.mark.asyncio
async def test_nutrition_log_crud_encryption_and_feedback(
    client: AsyncClient,
    registered_user: dict[str, str],
) -> None:
    """Test POST log, GET logs, Fernet encryption of note, feedback, and DELETE."""
    headers = registered_user["headers"]

    # 1. Log recommended Banana
    res1 = await client.post(
        "/api/wellness/nutrition/log",
        headers=headers,
        json={
            "food_id": "low_banana",
            "food_name": "Banana",
            "category": "Fruit",
            "mood_context": "low",
            "lang": "en",
        },
    )
    assert res1.status_code == 201
    data1 = res1.json()
    assert data1["food_name"] == "Banana"
    assert data1["today_count"] == 1
    assert "Banana" in data1["recovery_feedback"]
    assert "serotonin" in data1["recovery_feedback"].lower()

    # 2. Log custom healthy food with encrypted note
    secret_note = "Ate fresh guava after math exam"
    res2 = await client.post(
        "/api/wellness/nutrition/log",
        headers=headers,
        json={
            "food_id": None,
            "food_name": "Fresh Sprouts Salad",
            "category": "Vegetable",
            "mood_context": "stressed",
            "note": secret_note,
            "lang": "en",
        },
    )
    assert res2.status_code == 201
    data2 = res2.json()
    log2_id = data2["id"]
    assert data2["today_count"] == 2
    assert data2["note"] == secret_note
    assert "Fresh Sprouts Salad" in data2["recovery_feedback"]

    # Verify note is encrypted at rest in SQLite
    async with test_engine.connect() as conn:
        raw_note = (
            await conn.execute(
                text("SELECT note FROM nutrition_logs WHERE id = :id"), {"id": log2_id}
            )
        ).scalar_one()
        assert raw_note is not None
        assert raw_note != secret_note
        assert raw_note.startswith("gAAAAA")

    # 3. List logs newest-first
    list_res = await client.get("/api/wellness/nutrition/logs?lang=en", headers=headers)
    assert list_res.status_code == 200
    logs_payload = list_res.json()
    assert logs_payload["today_count"] == 2
    assert logs_payload["total_count"] == 2
    assert len(logs_payload["logs"]) == 2
    assert logs_payload["logs"][0]["id"] == log2_id
    assert logs_payload["logs"][0]["note"] == secret_note
    assert "Fresh Sprouts Salad" in logs_payload["summary_message"]

    # 4. Delete log entry
    del_res = await client.delete(f"/api/wellness/nutrition/logs/{log2_id}", headers=headers)
    assert del_res.status_code == 200

    # 5. Verify count updated
    list_after = await client.get("/api/wellness/nutrition/logs?lang=en", headers=headers)
    assert list_after.status_code == 200
    assert list_after.json()["today_count"] == 1
    assert list_after.json()["total_count"] == 1


@pytest.mark.asyncio
async def test_nutrition_log_user_isolation(
    client: AsyncClient,
    registered_user: dict[str, str],
    second_user: dict[str, str],
) -> None:
    """User B cannot view or delete User A's nutrition logs."""
    res_a = await client.post(
        "/api/wellness/nutrition/log",
        headers=registered_user["headers"],
        json={
            "food_id": "anxious_pumpkin_seeds",
            "food_name": "Pumpkin Seeds",
            "category": "Nuts & Seeds",
            "mood_context": "anxious",
        },
    )
    assert res_a.status_code == 201
    log_a_id = res_a.json()["id"]

    # User B sees 0 logs
    list_b = await client.get("/api/wellness/nutrition/logs", headers=second_user["headers"])
    assert list_b.status_code == 200
    assert list_b.json()["total_count"] == 0

    # User B cannot delete User A's log
    del_b = await client.delete(
        f"/api/wellness/nutrition/logs/{log_a_id}",
        headers=second_user["headers"],
    )
    assert del_b.status_code == 404


@pytest.mark.asyncio
async def test_nutrition_utc_z_serialization_for_naive_and_new_rows(
    client: AsyncClient,
    registered_user: dict[str, str],
) -> None:
    """Both existing naive DB rows and new logs always serialize created_at with trailing 'Z'."""
    headers = registered_user["headers"]
    uid = registered_user["user_id"]

    # 1. Insert an existing DB row storing a naive UTC datetime (2026-12-03 12:05:00)
    async with test_engine.begin() as conn:
        await conn.execute(
            text(
                "INSERT INTO nutrition_logs "
                "(id, user_id, food_id, food_name, category, mood_context, benefit_summary, note, created_at) "
                "VALUES (:id, :uid, :fid, :fname, :cat, :mood, :ben, :note, :ts)"
            ),
            {
                "id": "legacy-naive-row-1",
                "uid": uid,
                "fid": "low_banana",
                "fname": "Banana",
                "cat": "Fruit",
                "mood": "low",
                "ben": "Vitamin B6",
                "note": None,
                "ts": "2026-12-03 12:05:00",
            },
        )

    # 2. Create a new log via POST
    post_res = await client.post(
        "/api/wellness/nutrition/log",
        headers=headers,
        json={
            "food_id": "stressed_amla",
            "food_name": "Amla",
            "category": "Fruit",
            "mood_context": "stressed",
            "tz_offset_minutes": -330,
        },
    )
    assert post_res.status_code == 201
    assert post_res.json()["created_at"].endswith("Z")

    # 3. Verify GET /logs returns explicit 'Z' on BOTH new and legacy naive rows
    logs_res = await client.get(
        "/api/wellness/nutrition/logs?lang=en&tz_offset_minutes=-330",
        headers=headers,
    )
    assert logs_res.status_code == 200
    logs = logs_res.json()["logs"]
    assert len(logs) == 2
    for row in logs:
        assert row["created_at"].endswith("Z"), f"Missing 'Z' suffix in {row['created_at']}"

    legacy_row = next(r for r in logs if r["id"] == "legacy-naive-row-1")
    assert legacy_row["created_at"] == "2026-12-03T12:05:00Z"


@pytest.mark.asyncio
async def test_nutrition_today_count_local_day_boundary_ist(
    client: AsyncClient,
    registered_user: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Logs made at 12:15 AM IST (18:45 UTC prev day) count toward local today, not yesterday."""
    from datetime import datetime, timezone
    from app.routers import nutrition as nutrition_router

    headers = registered_user["headers"]
    uid = registered_user["user_id"]

    # Freeze "now" to 2026-12-03 20:00:00 UTC -> 2026-12-04 01:30:00 IST
    class _FixedDatetime(datetime):
        @classmethod
        def now(cls, tz=None):  # type: ignore[override]
            dt = datetime(2026, 12, 3, 20, 0, 0, tzinfo=timezone.utc)
            return dt if tz is not None else dt.replace(tzinfo=None)

    monkeypatch.setattr(nutrition_router, "datetime", _FixedDatetime)

    # Row A: 2026-12-03 18:45:00 UTC -> 2026-12-04 00:15:00 IST (SHOULD count for IST today Dec 4)
    # Row B: 2026-12-03 17:00:00 UTC -> 2026-12-03 22:30:00 IST (SHOULD NOT count for IST today Dec 4)
    async with test_engine.begin() as conn:
        await conn.execute(
            text(
                "INSERT INTO nutrition_logs "
                "(id, user_id, food_id, food_name, category, mood_context, benefit_summary, note, created_at) "
                "VALUES "
                "('ist-today-am', :uid, NULL, 'Kiwi', 'Fruit', 'anxious', 'Vitamin C', NULL, '2026-12-03 18:45:00'), "
                "('ist-prev-night', :uid, NULL, 'Oats', 'Whole Grain', 'tired', 'Fiber', NULL, '2026-12-03 17:00:00')"
            ),
            {"uid": uid},
        )

    # With IST offset (-330): only 'ist-today-am' is on Dec 4 IST
    res_ist = await client.get(
        "/api/wellness/nutrition/logs?lang=en&tz_offset_minutes=-330",
        headers=headers,
    )
    assert res_ist.status_code == 200
    data_ist = res_ist.json()
    assert data_ist["total_count"] == 2
    assert data_ist["today_count"] == 1
    assert "Kiwi" in data_ist["summary_message"]
    assert "Oats" not in data_ist["summary_message"]

    # Contrast with UTC offset (0): both rows are on Dec 3 UTC
    res_utc = await client.get(
        "/api/wellness/nutrition/logs?lang=en&tz_offset_minutes=0",
        headers=headers,
    )
    assert res_utc.status_code == 200
    assert res_utc.json()["today_count"] == 2

