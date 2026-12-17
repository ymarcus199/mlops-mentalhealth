"""Automated unit and integration tests for hospital finder and geocoding services.

All tests are 100% mocked; no real external network calls are made.
"""

from __future__ import annotations

import logging
from typing import Any
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from fastapi import HTTPException
from httpx import AsyncClient

from app.schemas.hospitals import GeocodeResult, HospitalResult
from app.services.geocode import (
    clear_geocode_cache,
    geocode_location,
)
from app.services.hospitals import (
    OVERPASS_MIRRORS,
    _classify_type,
    _format_address,
    _format_phone,
    build_overpass_query,
    clear_hospital_cache,
    haversine_distance_km,
    parse_overpass_elements,
    search_nearby_hospitals,
)


@pytest.fixture(autouse=True)
def reset_caches() -> None:
    """Clear in-memory caches before every test."""
    clear_hospital_cache()
    clear_geocode_cache()


# ---------------------------------------------------------------------------
# 1. Haversine Distance & Helpers
# ---------------------------------------------------------------------------


def test_haversine_distance_accuracy() -> None:
    """Verify haversine distance calculation matches known reference points."""
    # Same point
    assert haversine_distance_km(12.9716, 77.5946, 12.9716, 77.5946) == 0.0

    # Bengaluru to New Delhi: ~1740 km
    dist = haversine_distance_km(12.9716, 77.5946, 28.6139, 77.2090)
    assert 1730.0 <= dist <= 1750.0
    # Verified rounded to 1 decimal place
    assert dist == round(dist, 1)


def test_build_overpass_query_format() -> None:
    """Verify Overpass QL query syntax, safety, and coordinate interpolation."""
    query = build_overpass_query(lat=12.9716, lon=77.5946, radius=5000)
    assert 'nwr["amenity"="hospital"](around:5000,12.971600,77.594600);' in query
    assert 'nwr["healthcare"="psychiatrist"](around:5000,12.971600,77.594600);' in query
    assert (
        'nwr["amenity"="clinic"]["healthcare:speciality"~"psychiatry",i](around:5000,12.971600,77.594600);'
        in query
    )
    assert "out center tags;" in query
    assert "[out:json][timeout:8];" in query


def test_format_address_and_phone() -> None:
    """Test address and phone tag formatting."""
    tags_full_addr = {"addr:full": "123 MG Road, Bengaluru"}
    assert _format_address(tags_full_addr) == "123 MG Road, Bengaluru"

    tags_parts_addr = {
        "addr:housenumber": "42",
        "addr:street": "Brigade Road",
        "addr:city": "Bengaluru",
        "addr:postcode": "560001",
    }
    assert _format_address(tags_parts_addr) == "42, Brigade Road, Bengaluru, 560001"
    assert _format_address({}) is None

    tags_phone_multi = {"phone": "+91 80 1234 5678; +91 80 8765 4321"}
    assert _format_phone(tags_phone_multi) == "+91 80 1234 5678"

    tags_contact_phone = {"contact:phone": "+91 9999999999"}
    assert _format_phone(tags_contact_phone) == "+91 9999999999"
    assert _format_phone({}) is None


def test_facility_type_classification() -> None:
    """Verify correct classification of hospital vs psychiatric facilities."""
    assert _classify_type({"amenity": "hospital"}) == "hospital"
    assert _classify_type({"healthcare": "psychiatrist"}) == "psychiatric"
    assert (
        _classify_type({"amenity": "clinic", "healthcare:speciality": "psychiatry"})
        == "psychiatric"
    )
    assert (
        _classify_type({"amenity": "hospital", "description": "Mental health care and psychiatry"})
        == "psychiatric"
    )


# ---------------------------------------------------------------------------
# 2. Overpass Element Parsing
# ---------------------------------------------------------------------------


def test_parse_overpass_elements_nodes_and_ways() -> None:
    """Verify parsing of node and way/relation (center coordinate) elements."""
    elements = [
        {
            "type": "node",
            "id": 101,
            "lat": 12.9720,
            "lon": 77.5950,
            "tags": {
                "name": "Victoria Hospital",
                "amenity": "hospital",
                "addr:street": "Fort Road",
                "phone": "080-26701150",
            },
        },
        {
            "type": "way",
            "id": 202,
            "center": {"lat": 12.9800, "lon": 77.6000},
            "tags": {
                "name:en": "NIMHANS Outpatient Clinic",
                "healthcare": "psychiatrist",
            },
        },
        {
            "type": "relation",
            "id": 303,
            "center": {"lat": 12.9900, "lon": 77.6100},
            "tags": {
                "amenity": "hospital",
                # No name -> fallback
            },
        },
    ]

    results = parse_overpass_elements(elements, origin_lat=12.9716, origin_lon=77.5946)
    assert len(results) == 3

    # First item
    assert results[0].name == "Victoria Hospital"
    assert results[0].type == "hospital"
    assert results[0].address == "Fort Road"
    assert results[0].phone == "080-26701150"
    assert (
        "https://www.google.com/maps/dir/?api=1&destination=12.972,77.595"
        in results[0].directions_url
    )

    # Second item (psychiatric)
    assert results[1].name == "NIMHANS Outpatient Clinic"
    assert results[1].type == "psychiatric"

    # Third item (unnamed fallback)
    assert results[2].name == "Unnamed hospital"
    assert results[2].type == "hospital"


def test_parse_overpass_deduplication_and_limit() -> None:
    """Verify deduplication of same name/close location and top 10 limit."""
    origin_lat, origin_lon = 12.9716, 77.5946
    elements = []

    # Add duplicate hospital at almost identical location (<50m)
    elements.append(
        {
            "type": "node",
            "id": 1,
            "lat": 12.9720,
            "lon": 77.5950,
            "tags": {"name": "St. Martha's Hospital", "amenity": "hospital"},
        }
    )
    elements.append(
        {
            "type": "way",
            "id": 2,
            "center": {"lat": 12.9721, "lon": 77.5951},
            "tags": {"name": "St. Martha's Hospital", "amenity": "hospital"},
        }
    )

    # Add 12 distinct hospitals at increasing distances
    for i in range(12):
        elements.append(
            {
                "type": "node",
                "id": 100 + i,
                "lat": 12.9716 + (i * 0.01),
                "lon": 77.5946 + (i * 0.01),
                "tags": {"name": f"Hospital {i + 1}", "amenity": "hospital"},
            }
        )

    results = parse_overpass_elements(elements, origin_lat=origin_lat, origin_lon=origin_lon)

    # De-duplicated St. Martha's should only appear once
    marthas = [r for r in results if r.name == "St. Martha's Hospital"]
    assert len(marthas) == 1

    # Total results must not exceed 10
    assert len(results) <= 10
    # Must be sorted ascending by distance
    distances = [r.distance_km for r in results]
    assert distances == sorted(distances)


# ---------------------------------------------------------------------------
# 3. Hospital Search Service (Mocked HTTP & Mirror Failover)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_search_nearby_hospitals_first_mirror_success() -> None:
    """Verify successful response on the primary Overpass mirror."""
    mock_payload = {
        "elements": [
            {
                "type": "node",
                "id": 1,
                "lat": 12.9720,
                "lon": 77.5950,
                "tags": {"name": "City General Hospital", "amenity": "hospital"},
            }
        ]
    }

    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_response = httpx.Response(200, json=mock_payload)
    mock_client.post.return_value = mock_response

    results, hint = await search_nearby_hospitals(
        lat=12.9716, lon=77.5946, radius=5000, client=mock_client
    )

    assert len(results) == 1
    assert results[0].name == "City General Hospital"
    assert hint is None
    # Only the first mirror was called
    assert mock_client.post.call_count == 1


@pytest.mark.asyncio
async def test_search_nearby_hospitals_mirror_failover() -> None:
    """Verify that when mirror 1 fails (504 gateway timeout), mirror 2 is called and succeeds."""
    mock_payload = {
        "elements": [
            {
                "type": "node",
                "id": 2,
                "lat": 12.9750,
                "lon": 77.5980,
                "tags": {"name": "Backup Hospital", "amenity": "hospital"},
            }
        ]
    }

    mock_client = AsyncMock(spec=httpx.AsyncClient)
    # First mirror: 504 Gateway Timeout; Second mirror: 200 OK
    resp_504 = httpx.Response(504, text="Gateway Timeout")
    resp_200 = httpx.Response(200, json=mock_payload)
    mock_client.post.side_effect = [resp_504, resp_200]

    results, hint = await search_nearby_hospitals(
        lat=12.9716, lon=77.5946, radius=5000, client=mock_client
    )

    assert len(results) == 1
    assert results[0].name == "Backup Hospital"
    assert hint is None
    assert mock_client.post.call_count == 2


@pytest.mark.asyncio
async def test_search_nearby_hospitals_mirror_timeout_failover() -> None:
    """Verify that when mirror 1 times out with TimeoutException, mirror 2 succeeds."""
    mock_payload = {
        "elements": [
            {
                "type": "node",
                "id": 3,
                "lat": 12.9750,
                "lon": 77.5980,
                "tags": {"name": "Resilient Hospital", "amenity": "hospital"},
            }
        ]
    }

    mock_client = AsyncMock(spec=httpx.AsyncClient)
    req = httpx.Request("POST", OVERPASS_MIRRORS[0])
    timeout_exc = httpx.TimeoutException("Timed out after 8s", request=req)
    resp_200 = httpx.Response(200, json=mock_payload)
    mock_client.post.side_effect = [timeout_exc, resp_200]

    results, hint = await search_nearby_hospitals(
        lat=12.9716, lon=77.5946, radius=5000, client=mock_client
    )

    assert len(results) == 1
    assert results[0].name == "Resilient Hospital"
    assert mock_client.post.call_count == 2


@pytest.mark.asyncio
async def test_search_nearby_hospitals_all_mirrors_fail_raises_503() -> None:
    """Verify HTTP 503 is raised with friendly helpline message when all mirrors fail."""
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    # Fail all mirrors
    mock_client.post.return_value = httpx.Response(503, text="Service Unavailable")

    with pytest.raises(HTTPException) as exc_info:
        await search_nearby_hospitals(lat=12.9716, lon=77.5946, radius=5000, client=mock_client)

    assert exc_info.value.status_code == 503
    assert "helplines remain available" in exc_info.value.detail.lower()
    assert mock_client.post.call_count == len(OVERPASS_MIRRORS)


@pytest.mark.asyncio
async def test_search_nearby_hospitals_empty_result_returns_hint() -> None:
    """Verify empty Overpass response returns empty list and helpful expansion hint."""
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.post.return_value = httpx.Response(200, json={"elements": []})

    results, hint = await search_nearby_hospitals(
        lat=12.9716, lon=77.5946, radius=5000, client=mock_client
    )

    assert results == []
    assert hint is not None
    assert "expanding your search up to 25 km" in hint


@pytest.mark.asyncio
async def test_search_nearby_hospitals_caching() -> None:
    """Verify in-memory caching serves second request without making an HTTP call."""
    mock_payload = {
        "elements": [
            {
                "type": "node",
                "id": 1,
                "lat": 12.9720,
                "lon": 77.5950,
                "tags": {"name": "Cached Hospital", "amenity": "hospital"},
            }
        ]
    }

    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.post.return_value = httpx.Response(200, json=mock_payload)

    # First call: hits client
    res1, _ = await search_nearby_hospitals(
        lat=12.9716, lon=77.5946, radius=5000, client=mock_client
    )
    assert len(res1) == 1
    assert mock_client.post.call_count == 1

    # Second call (same rounded coords: 12.97, 77.59, 5000): served from cache
    res2, _ = await search_nearby_hospitals(
        lat=12.9718, lon=77.5944, radius=5000, client=mock_client
    )
    assert len(res2) == 1
    assert res2[0].name == "Cached Hospital"
    assert mock_client.post.call_count == 1  # No additional network call!


# ---------------------------------------------------------------------------
# 4. Geocode Service Tests (Mocked HTTP & Rate Limiting)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_geocode_location_success() -> None:
    """Verify Nominatim geocoding parses results correctly."""
    mock_data = [
        {
            "display_name": "Bengaluru, Bangalore Urban, Karnataka, India",
            "lat": "12.9715987",
            "lon": "77.5945627",
        },
        {
            "display_name": "Bengaluru International Airport, Devanahalli, Karnataka, India",
            "lat": "13.198906",
            "lon": "77.706813",
        },
    ]

    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.get.return_value = httpx.Response(200, json=mock_data)

    results, hint = await geocode_location("Bengaluru", client=mock_client)

    assert len(results) == 2
    assert results[0].name == "Bengaluru, Bangalore Urban, Karnataka, India"
    assert abs(results[0].lat - 12.9715987) < 1e-5
    assert abs(results[0].lon - 77.5945627) < 1e-5
    assert hint is None


@pytest.mark.asyncio
async def test_geocode_location_empty_returns_hint() -> None:
    """Verify empty Nominatim response returns empty list and helpful hint."""
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.get.return_value = httpx.Response(200, json=[])

    results, hint = await geocode_location("NonExistentCity12345", client=mock_client)

    assert results == []
    assert hint is not None
    assert "No locations found" in hint


@pytest.mark.asyncio
async def test_geocode_location_failure_raises_503() -> None:
    """Verify upstream failure raises 503."""
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.get.return_value = httpx.Response(502, text="Bad Gateway")

    with pytest.raises(HTTPException) as exc_info:
        await geocode_location("Bengaluru", client=mock_client)

    assert exc_info.value.status_code == 503
    assert "temporarily unavailable" in exc_info.value.detail.lower()


@pytest.mark.asyncio
async def test_geocode_location_caching() -> None:
    """Verify 24-hour caching for geocode results."""
    mock_data = [{"display_name": "Mysuru, Karnataka, India", "lat": "12.2958", "lon": "76.6394"}]

    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.get.return_value = httpx.Response(200, json=mock_data)

    res1, _ = await geocode_location("Mysuru", client=mock_client)
    assert len(res1) == 1
    assert mock_client.get.call_count == 1

    # Second call (case-insensitive) served from cache
    res2, _ = await geocode_location("mysuru", client=mock_client)
    assert len(res2) == 1
    assert mock_client.get.call_count == 1


# ---------------------------------------------------------------------------
# 5. API Router Integration Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_hospitals_endpoint_auth_required(client: AsyncClient) -> None:
    """Verify GET /api/hospitals rejects unauthenticated requests with 401."""
    resp = await client.get("/api/hospitals?lat=12.9716&lon=77.5946&radius=5000")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_geocode_endpoint_auth_required(client: AsyncClient) -> None:
    """Verify GET /api/geocode rejects unauthenticated requests with 401."""
    resp = await client.get("/api/geocode?q=Bengaluru")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_hospitals_endpoint_validation_errors(
    client: AsyncClient, guest_user: dict[str, Any]
) -> None:
    """Verify strict query validation on coordinates and radius with 422."""
    headers = guest_user["headers"]

    # Lat out of range (> 90)
    r1 = await client.get("/api/hospitals?lat=95.0&lon=77.59&radius=5000", headers=headers)
    assert r1.status_code == 422

    # Lat out of range (< -90)
    r2 = await client.get("/api/hospitals?lat=-95.0&lon=77.59&radius=5000", headers=headers)
    assert r2.status_code == 422

    # Lon out of range (> 180)
    r3 = await client.get("/api/hospitals?lat=12.97&lon=185.0&radius=5000", headers=headers)
    assert r3.status_code == 422

    # Radius below minimum (< 500)
    r4 = await client.get("/api/hospitals?lat=12.97&lon=77.59&radius=100", headers=headers)
    assert r4.status_code == 422

    # Radius above maximum (> 25000)
    r5 = await client.get("/api/hospitals?lat=12.97&lon=77.59&radius=30000", headers=headers)
    assert r5.status_code == 422

    # Missing parameters
    r6 = await client.get("/api/hospitals", headers=headers)
    assert r6.status_code == 422


@pytest.mark.asyncio
async def test_geocode_endpoint_validation_errors(
    client: AsyncClient, guest_user: dict[str, Any]
) -> None:
    """Verify strict validation on geocode query string with 422."""
    headers = guest_user["headers"]

    # Length < 2
    r1 = await client.get("/api/geocode?q=a", headers=headers)
    assert r1.status_code == 422

    # Length > 100
    r2 = await client.get(f"/api/geocode?q={'x' * 105}", headers=headers)
    assert r2.status_code == 422

    # Missing query
    r3 = await client.get("/api/geocode", headers=headers)
    assert r3.status_code == 422


@pytest.mark.asyncio
async def test_hospitals_endpoint_success(
    client: AsyncClient, registered_user: dict[str, Any]
) -> None:
    """Verify authenticated user can fetch hospitals successfully."""
    headers = registered_user["headers"]

    sample_results = [
        HospitalResult(
            name="Apollo Hospital",
            address="Bannerghatta Road, Bengaluru",
            phone="080-26304050",
            lat=12.8945,
            lon=77.5982,
            distance_km=2.4,
            type="hospital",
            directions_url="https://www.google.com/maps/dir/?api=1&destination=12.8945,77.5982",
        )
    ]

    with patch(
        "app.routers.hospitals.search_nearby_hospitals",
        new=AsyncMock(return_value=(sample_results, None)),
    ):
        resp = await client.get(
            "/api/hospitals?lat=12.8945&lon=77.5982&radius=5000",
            headers=headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == 1
        assert data["results"][0]["name"] == "Apollo Hospital"
        assert data["results"][0]["type"] == "hospital"
        assert data["results"][0]["distance_km"] == 2.4
        assert data["hint"] is None


@pytest.mark.asyncio
async def test_geocode_endpoint_success(
    client: AsyncClient, registered_user: dict[str, Any]
) -> None:
    """Verify authenticated user can geocode a location string."""
    headers = registered_user["headers"]

    sample_results = [GeocodeResult(name="New Delhi, Delhi, India", lat=28.6139, lon=77.2090)]

    with patch(
        "app.routers.geocode.geocode_location",
        new=AsyncMock(return_value=(sample_results, None)),
    ):
        resp = await client.get("/api/geocode?q=New Delhi", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == 1
        assert data["results"][0]["name"] == "New Delhi, Delhi, India"
        assert data["results"][0]["lat"] == 28.6139
        assert data["results"][0]["lon"] == 77.2090


# ---------------------------------------------------------------------------
# 6. Location Privacy Guarantee: No Coordinates or Query in Logs
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_privacy_guarantee_no_coordinates_or_query_in_logs(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Verify user coordinates and search queries are NEVER written to application logs."""
    secret_lat = 14.123456
    secret_lon = 78.654321
    secret_query = "SecretCampusLocationBengaluru999"

    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.post.return_value = httpx.Response(200, json={"elements": []})
    mock_client.get.return_value = httpx.Response(200, json=[])

    with caplog.at_level(logging.DEBUG):
        await search_nearby_hospitals(
            lat=secret_lat, lon=secret_lon, radius=5000, client=mock_client
        )
        await geocode_location(query=secret_query, client=mock_client)

    all_logs = " ".join(record.message for record in caplog.records)

    # Coordinates must NOT appear anywhere in the logs
    assert "14.123456" not in all_logs
    assert "78.654321" not in all_logs
    assert "14.12" not in all_logs
    assert "78.65" not in all_logs

    # Search query string must NOT appear anywhere in the logs
    assert secret_query not in all_logs
    assert "SecretCampusLocation" not in all_logs
