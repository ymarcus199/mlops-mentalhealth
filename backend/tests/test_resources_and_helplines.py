"""Tests for resources, helplines, hospitals (501 in Phase 1), and health check."""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_resources(client: AsyncClient) -> None:
    """Test retrieving self-care resources across languages and categories."""
    # English
    res_en = await client.get("/api/resources?lang=en")
    assert res_en.status_code == 200
    items_en = res_en.json()
    assert len(items_en) >= 15
    assert any(i["category"] == "breathing" for i in items_en)
    assert any(i["category"] == "useful_links" for i in items_en)

    # Filter by category
    res_filtered = await client.get("/api/resources?lang=en&category=breathing")
    assert res_filtered.status_code == 200
    for item in res_filtered.json():
        assert item["category"] == "breathing"

    # Hindi
    res_hi = await client.get("/api/resources?lang=hi")
    assert res_hi.status_code == 200
    assert len(res_hi.json()) >= 15

    # Kannada
    res_kn = await client.get("/api/resources?lang=kn")
    assert res_kn.status_code == 200
    assert len(res_kn.json()) >= 15


@pytest.mark.asyncio
async def test_resources_identical_ids_across_languages(client: AsyncClient) -> None:
    """Ensure resources_en, resources_hi, resources_kn have identical IDs in identical order."""
    res_en = await client.get("/api/resources?lang=en")
    res_hi = await client.get("/api/resources?lang=hi")
    res_kn = await client.get("/api/resources?lang=kn")

    ids_en = [r["id"] for r in res_en.json()]
    ids_hi = [r["id"] for r in res_hi.json()]
    ids_kn = [r["id"] for r in res_kn.json()]

    assert len(ids_en) >= 15
    assert ids_en == ids_hi, f"Mismatch between EN and HI resource IDs: {set(ids_en) ^ set(ids_hi)}"
    assert ids_en == ids_kn, f"Mismatch between EN and KN resource IDs: {set(ids_en) ^ set(ids_kn)}"


@pytest.mark.asyncio
async def test_get_helplines_exact_set(client: AsyncClient) -> None:
    """Test helplines endpoint returns the exact set specified in SPEC section 7."""
    res = await client.get("/api/helplines?lang=en")
    assert res.status_code == 200
    helplines = res.json()
    assert len(helplines) == 6

    approved_numbers = {
        "14416",
        "1800-599-0019",
        "9152987821",
        "9999 666 555",
        "080-46110007",
        "112",
    }
    actual_numbers = {h["number"] for h in helplines}
    assert actual_numbers == approved_numbers, (
        f"Unexpected helplines: {actual_numbers ^ approved_numbers}"
    )

    # Verify last_verified is present on all helplines
    for h in helplines:
        assert h.get("last_verified") is not None
        assert len(h["last_verified"]) == 10  # YYYY-MM-DD

    # Test multilingual localized helplines
    res_hi = await client.get("/api/helplines?lang=hi")
    assert res_hi.status_code == 200
    for h in res_hi.json():
        assert len(h["description"]) > 5
        assert len(h["hours"]) > 0

    res_kn = await client.get("/api/helplines?lang=kn")
    assert res_kn.status_code == 200
    for h in res_kn.json():
        assert len(h["description"]) > 5
        assert len(h["hours"]) > 0


@pytest.mark.asyncio
async def test_companion_resource_retrieval_wiring() -> None:
    """Ensure companion resource retrieval correctly queries the newly expanded resource files."""
    from app.services.companion import _retrieve_resources

    # Breathing query in English
    res_en = _retrieve_resources("I need help with breathing and panic", lang="en")
    assert len(res_en) > 0
    assert any("breathing" in r["category"] or "grounding" in r["category"] for r in res_en)

    # Sleep query in Hindi
    res_hi = _retrieve_resources("नींद नहीं आ रही है", lang="hi")
    assert len(res_hi) > 0

    # Stress query in Kannada
    res_kn = _retrieve_resources("ಪರೀಕ್ಷಾ ಒತ್ತಡ ಮತ್ತು ಆತಂಕ", lang="kn")
    assert len(res_kn) > 0


@pytest.mark.asyncio
async def test_hospitals_requires_auth(client: AsyncClient) -> None:
    """Hospital proximity search is implemented in Phase 4 and requires authentication."""
    res = await client.get("/api/hospitals?lat=12.9716&lon=77.5946&radius=5000")
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient) -> None:
    """Health check reports healthy database and active encryption."""
    res = await client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["database"] == "ok"
    assert data["encryption"] == "active"
