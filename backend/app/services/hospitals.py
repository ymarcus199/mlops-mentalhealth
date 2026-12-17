"""Hospital proximity search service using OpenStreetMap Overpass API.

Meets all privacy guarantees:
- Never persists coordinates in database.
- Never writes coordinates or query URLs to logs.
- Failover across multiple public mirrors.
- Bounded LRU in-memory cache with 10-minute TTL.
"""

from __future__ import annotations

import collections
import logging
import math
import time
from typing import Any

import httpx
from fastapi import HTTPException, status

from app.schemas.hospitals import HospitalResult

logger = logging.getLogger(__name__)

# Public Overpass API mirrors in order of trial
OVERPASS_MIRRORS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]

USER_AGENT = "Sahaay/1.0 (student project; contact: student-support@sahaay.org)"
OVERPASS_TIMEOUT_SECONDS = 3.5
MAX_TOTAL_OVERPASS_TIME = 8.0
CACHE_TTL_SECONDS = 600.0  # 10 minutes
CACHE_MAX_ENTRIES = 500

# Capped in-memory cache: (lat_rounded, lon_rounded, radius) -> (timestamp, list[HospitalResult])
_HOSPITAL_CACHE: collections.OrderedDict[
    tuple[float, float, int], tuple[float, list[HospitalResult]]
] = collections.OrderedDict()


def clear_hospital_cache() -> None:
    """Clear in-memory hospital search cache (primarily for unit tests)."""
    _HOSPITAL_CACHE.clear()


def haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate the great-circle distance between two coordinates in kilometers using Haversine formula."""
    r = 6371.0  # Earth radius in kilometers
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2.0) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(r * c, 1)


def _format_address(tags: dict[str, Any]) -> str | None:
    """Extract a human-readable address from OSM addr:* tags."""
    if "addr:full" in tags and str(tags["addr:full"]).strip():
        return str(tags["addr:full"]).strip()

    parts: list[str] = []
    for key in ("addr:housenumber", "addr:street", "addr:suburb", "addr:city", "addr:postcode"):
        val = tags.get(key)
        if val and str(val).strip():
            parts.append(str(val).strip())

    if parts:
        return ", ".join(parts)
    return None


def _format_phone(tags: dict[str, Any]) -> str | None:
    """Extract and sanitize telephone contact from OSM tags."""
    for key in ("phone", "contact:phone", "emergency:phone"):
        val = tags.get(key)
        if val and str(val).strip():
            cleaned = str(val).strip()
            # If multiple numbers separated by semicolon or comma, use first
            if ";" in cleaned:
                cleaned = cleaned.split(";")[0].strip()
            elif "," in cleaned:
                cleaned = cleaned.split(",")[0].strip()
            return cleaned
    return None


def _classify_type(tags: dict[str, Any]) -> str:
    """Classify facility into 'psychiatric' or 'hospital'."""
    healthcare = str(tags.get("healthcare", "")).lower()
    speciality = str(tags.get("healthcare:speciality", "")).lower()
    amenity = str(tags.get("amenity", "")).lower()
    description = str(tags.get("description", "")).lower()

    if (
        healthcare == "psychiatrist"
        or "psychiatry" in speciality
        or "psychiatric" in amenity
        or "psychiatry" in description
        or "mental" in speciality
    ):
        return "psychiatric"
    return "hospital"


def build_overpass_query(lat: float, lon: float, radius: int) -> str:
    """Build Overpass QL query strictly from validated numbers.

    Safe from injection because lat, lon, and radius are strictly numeric.
    """
    return (
        f"[out:json][timeout:8];\n"
        f"(\n"
        f'  nwr["amenity"="hospital"](around:{radius:d},{lat:.6f},{lon:.6f});\n'
        f'  nwr["healthcare"="psychiatrist"](around:{radius:d},{lat:.6f},{lon:.6f});\n'
        f'  nwr["amenity"="clinic"]["healthcare:speciality"~"psychiatry",i](around:{radius:d},{lat:.6f},{lon:.6f});\n'
        f");\n"
        f"out center tags;\n"
    )


async def _fetch_from_mirror(
    client: httpx.AsyncClient,
    mirror_url: str,
    query: str,
    timeout: float = OVERPASS_TIMEOUT_SECONDS,
) -> dict[str, Any] | None:
    """Attempt a POST request to an Overpass mirror, returning JSON dict or None."""
    start_time = time.monotonic()
    try:
        response = await client.post(
            mirror_url,
            data={"data": query},
            headers={"User-Agent": USER_AGENT},
            timeout=httpx.Timeout(timeout, connect=min(2.0, timeout)),
        )
        duration = time.monotonic() - start_time
        if response.status_code == 200:
            try:
                data = response.json()
                logger.info(
                    "Overpass query succeeded via mirror (status=%d, duration=%.2fs)",
                    response.status_code,
                    duration,
                )
                return data  # type: ignore[no-any-return]
            except Exception:
                logger.warning(
                    "Overpass mirror returned 200 with malformed JSON (duration=%.2fs)",
                    duration,
                )
                return None
        elif response.status_code in (429, 504, 502, 503):
            logger.warning(
                "Overpass mirror busy or timed out (status=%d, duration=%.2fs)",
                response.status_code,
                duration,
            )
            return None
        else:
            logger.warning(
                "Overpass mirror failed with unexpected status (status=%d, duration=%.2fs)",
                response.status_code,
                duration,
            )
            return None
    except httpx.TimeoutException:
        duration = time.monotonic() - start_time
        logger.warning("Overpass mirror timed out after %.2fs", duration)
        return None
    except Exception as exc:
        duration = time.monotonic() - start_time
        logger.warning(
            "Overpass mirror error: %s (duration=%.2fs)",
            type(exc).__name__,
            duration,
        )
        return None


def parse_overpass_elements(
    elements: list[dict[str, Any]],
    origin_lat: float,
    origin_lon: float,
) -> list[HospitalResult]:
    """Parse, filter, de-duplicate, and sort OSM Overpass elements."""
    raw_results: list[HospitalResult] = []

    for el in elements:
        tags = el.get("tags", {})
        name = tags.get("name") or tags.get("name:en")
        name = "Unnamed hospital" if not name or not str(name).strip() else str(name).strip()

        # Coordinates for node vs way/relation
        el_lat = el.get("lat")
        el_lon = el.get("lon")
        if el_lat is None or el_lon is None:
            center = el.get("center", {})
            el_lat = center.get("lat")
            el_lon = center.get("lon")

        if el_lat is None or el_lon is None:
            continue

        try:
            el_lat_f = float(el_lat)
            el_lon_f = float(el_lon)
        except (ValueError, TypeError):
            continue

        dist_km = haversine_distance_km(origin_lat, origin_lon, el_lat_f, el_lon_f)
        facility_type = _classify_type(tags)
        directions_url = f"https://www.google.com/maps/dir/?api=1&destination={el_lat_f},{el_lon_f}"

        raw_results.append(
            HospitalResult(
                name=name,
                address=_format_address(tags),
                phone=_format_phone(tags),
                lat=el_lat_f,
                lon=el_lon_f,
                distance_km=dist_km,
                type=facility_type,  # type: ignore[arg-type]
                directions_url=directions_url,
            )
        )

    # De-duplicate entries with same name and nearly same location (< 50m / 0.05 km)
    deduped: list[HospitalResult] = []
    for item in raw_results:
        is_dup = False
        for existing in deduped:
            if existing.name.lower() == item.name.lower():
                dist_between = haversine_distance_km(existing.lat, existing.lon, item.lat, item.lon)
                if dist_between < 0.05:  # within ~50 meters
                    is_dup = True
                    break
        if not is_dup:
            deduped.append(item)

    # Sort ascending by distance, return top 10
    deduped.sort(key=lambda h: h.distance_km)
    return deduped[:10]


async def search_nearby_hospitals(
    lat: float,
    lon: float,
    radius: int = 5000,
    client: httpx.AsyncClient | None = None,
) -> tuple[list[HospitalResult], str | None]:
    """Find nearby mental health hospitals and clinics using Overpass API with multi-mirror failover.

    Returns:
        tuple of (results, hint)
    Raises:
        HTTPException(503): When all upstream mirrors fail or time out.
    """
    total_start = time.monotonic()
    now = time.time()
    cache_key = (round(lat, 2), round(lon, 2), radius)

    # 1. Check in-memory LRU cache (10 min TTL)
    if cache_key in _HOSPITAL_CACHE:
        cached_time, cached_results = _HOSPITAL_CACHE[cache_key]
        if now - cached_time < CACHE_TTL_SECONDS:
            # Move to end (most recently used)
            _HOSPITAL_CACHE.move_to_end(cache_key)
            logger.info(
                "Hospital search served from cache in %.4fs", time.monotonic() - total_start
            )
            if not cached_results:
                return (
                    [],
                    "No medical facilities found within this radius. Try expanding your search up to 25 km.",
                )
            return cached_results, None
        else:
            # Expired
            del _HOSPITAL_CACHE[cache_key]

    query = build_overpass_query(lat=lat, lon=lon, radius=radius)
    raw_data: dict[str, Any] | None = None

    # 2. Sequential failover across Overpass mirrors with strict total deadline
    manage_client = client is None
    active_client = (
        client if client is not None else httpx.AsyncClient(timeout=OVERPASS_TIMEOUT_SECONDS + 2.0)
    )

    try:
        for mirror_url in OVERPASS_MIRRORS:
            elapsed = time.monotonic() - total_start
            if elapsed >= MAX_TOTAL_OVERPASS_TIME:
                logger.warning(
                    "Total Overpass search deadline reached (elapsed=%.2fs); skipping remaining mirrors",
                    elapsed,
                )
                break
            remaining = max(1.0, MAX_TOTAL_OVERPASS_TIME - elapsed)
            mirror_timeout = min(OVERPASS_TIMEOUT_SECONDS, remaining)
            raw_data = await _fetch_from_mirror(
                active_client, mirror_url, query, timeout=mirror_timeout
            )
            if raw_data is not None:
                break
    finally:
        if manage_client:
            await active_client.aclose()

    # 3. Handle upstream failure
    if raw_data is None:
        duration = time.monotonic() - total_start
        logger.error("All Overpass mirrors failed or timed out (total_duration=%.2fs)", duration)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Nearby hospital search is temporarily unavailable. Emergency helplines remain available at all times.",
        )

    # 4. Parse elements
    elements = raw_data.get("elements", [])
    top_results = parse_overpass_elements(elements, origin_lat=lat, origin_lon=lon)

    # 5. Save to LRU cache
    if len(_HOSPITAL_CACHE) >= CACHE_MAX_ENTRIES:
        _HOSPITAL_CACHE.popitem(last=False)  # Evict oldest entry
    _HOSPITAL_CACHE[cache_key] = (now, top_results)

    duration = time.monotonic() - total_start
    logger.info(
        "Hospital search completed successfully: %d results found (duration=%.2fs)",
        len(top_results),
        duration,
    )

    if not top_results:
        return (
            [],
            "No medical facilities found within this radius. Try expanding your search up to 25 km.",
        )

    return top_results, None
