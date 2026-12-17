"""Tests for PHQ-9 and GAD-7 screening questionnaires, scoring boundaries, and item 9."""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_screening_questionnaires(client: AsyncClient) -> None:
    """Test retrieving PHQ-9 and GAD-7 questionnaires in English."""
    res_phq = await client.get("/api/screening/phq9?lang=en")
    assert res_phq.status_code == 200
    phq = res_phq.json()
    assert phq["type"] == "phq9"
    assert len(phq["questions"]) == 9

    res_gad = await client.get("/api/screening/gad7?lang=en")
    assert res_gad.status_code == 200
    gad = res_gad.json()
    assert gad["type"] == "gad7"
    assert len(gad["questions"]) == 7


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("answers", "expected_total", "expected_severity", "expected_item9"),
    [
        # PHQ-9 severity bands:
        ([0, 0, 0, 0, 0, 0, 0, 0, 0], 0, "minimal", False),
        ([1, 0, 1, 0, 1, 0, 1, 0, 0], 4, "minimal", False),
        ([1, 1, 1, 1, 1, 0, 0, 0, 0], 5, "mild", False),
        ([1, 1, 1, 1, 1, 1, 1, 1, 1], 9, "mild", True),  # item 9 is 1
        ([2, 2, 1, 1, 1, 1, 1, 1, 0], 10, "moderate", False),
        ([2, 2, 2, 2, 2, 1, 1, 1, 1], 14, "moderate", True),
        ([2, 2, 2, 2, 2, 2, 2, 1, 0], 15, "moderately severe", False),
        ([3, 2, 2, 2, 2, 2, 2, 2, 2], 19, "moderately severe", True),
        ([3, 3, 3, 2, 2, 2, 2, 2, 1], 20, "severe", True),
        ([3, 3, 3, 3, 3, 3, 3, 3, 3], 27, "severe", True),
    ],
)
async def test_phq9_scoring_boundaries(
    client: AsyncClient,
    registered_user: dict[str, str],
    answers: list[int],
    expected_total: int,
    expected_severity: str,
    expected_item9: bool,
) -> None:
    """Validate PHQ-9 scoring bands and item 9 flag logic at every boundary."""
    res = await client.post(
        "/api/screening/phq9",
        headers=registered_user["headers"],
        json={"answers": answers},
    )
    assert res.status_code == 201
    data = res.json()
    assert data["total"] == expected_total
    assert data["severity_label"] == expected_severity
    assert data["item9_flag"] == expected_item9
    assert "interpretation" in data
    # Verify neutral clinical wording (never "you have depression")
    assert "you have depression" not in data["interpretation"].lower()
    assert len(data["next_steps"]) > 0

    # Item 9 triggers crisis SOS flow with helplines
    if expected_item9:
        assert data["sos"] is not None
        assert len(data["sos"]["helplines"]) == 6
        assert data["sos"]["show_hospitals"] is True
    else:
        assert data["sos"] is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("answers", "expected_total", "expected_severity"),
    [
        # GAD-7 severity bands:
        ([0, 0, 0, 0, 0, 0, 0], 0, "minimal"),
        ([1, 0, 1, 0, 1, 0, 1], 4, "minimal"),
        ([1, 1, 1, 1, 1, 0, 0], 5, "mild"),
        ([2, 2, 1, 1, 1, 1, 1], 9, "mild"),
        ([2, 2, 2, 2, 1, 1, 0], 10, "moderate"),
        ([2, 2, 2, 2, 2, 2, 2], 14, "moderate"),
        ([3, 2, 2, 2, 2, 2, 2], 15, "severe"),
        ([3, 3, 3, 3, 3, 3, 3], 21, "severe"),
    ],
)
async def test_gad7_scoring_boundaries(
    client: AsyncClient,
    registered_user: dict[str, str],
    answers: list[int],
    expected_total: int,
    expected_severity: str,
) -> None:
    """Validate GAD-7 scoring bands at every boundary."""
    res = await client.post(
        "/api/screening/gad7",
        headers=registered_user["headers"],
        json={"answers": answers},
    )
    assert res.status_code == 201
    data = res.json()
    assert data["total"] == expected_total
    assert data["severity_label"] == expected_severity


@pytest.mark.asyncio
async def test_screening_validation_errors(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """Submitting wrong number of answers or values outside 0-3 returns 422."""
    # Too few answers for PHQ-9 (8 instead of 9)
    res_short = await client.post(
        "/api/screening/phq9",
        headers=registered_user["headers"],
        json={"answers": [1, 1, 1, 1, 1, 1, 1, 1]},
    )
    assert res_short.status_code == 422

    # Value out of range (>3)
    res_range = await client.post(
        "/api/screening/gad7",
        headers=registered_user["headers"],
        json={"answers": [1, 2, 4, 1, 0, 1, 2]},
    )
    assert res_range.status_code == 422


@pytest.mark.asyncio
async def test_screening_auth_required(client: AsyncClient) -> None:
    """Submitting screening results requires authentication."""
    res = await client.post(
        "/api/screening/phq9",
        json={"answers": [0, 0, 0, 0, 0, 0, 0, 0, 0]},
    )
    assert res.status_code == 401


@pytest.mark.asyncio
@pytest.mark.parametrize("stype", ["phq9", "gad7"])
@pytest.mark.parametrize("lang", ["hi", "kn"])
async def test_screening_multilingual_questionnaires(
    client: AsyncClient, stype: str, lang: str
) -> None:
    """Retrieve PHQ-9 and GAD-7 in Hindi and Kannada with needs_native_review flag."""
    res = await client.get(f"/api/screening/{stype}?lang={lang}")
    assert res.status_code == 200
    data = res.json()
    assert data["type"] == stype
    assert data["needs_native_review"] is True
    expected_len = 9 if stype == "phq9" else 7
    assert len(data["questions"]) == expected_len
    # Check that option scores are 0-3
    for q in data["questions"]:
        assert len(q["options"]) == 4
        scores = [opt["score"] for opt in q["options"]]
        assert scores == [0, 1, 2, 3]
