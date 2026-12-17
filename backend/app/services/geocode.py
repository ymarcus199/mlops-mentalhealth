"""Nominatim forward geocoding service for Indian cities and PIN codes.

Strictly follows OpenStreetMap Nominatim Usage Policy:
- Maximum 1 upstream request per second across the application.
- Descriptive User-Agent header with contact email.
- 24-hour in-memory LRU cache.
- Hard restriction to countrycodes=in.
- Privacy guarantee: never logs search query strings or coordinates.
"""

from __future__ import annotations

import asyncio
import collections
import logging
import time
from typing import Any

import httpx
from fastapi import HTTPException, status

from app.schemas.hospitals import GeocodeResult

logger = logging.getLogger(__name__)

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "Sahaay/1.0 (student project; contact: student-support@sahaay.org)"
GEOCODE_TIMEOUT_SECONDS = 8.0
GEOCODE_CACHE_TTL = 86400.0  # 24 hours
GEOCODE_MAX_ENTRIES = 1000

# Bounded LRU cache: query_lower -> (timestamp, list[GeocodeResult])
_GEOCODE_CACHE: collections.OrderedDict[str, tuple[float, list[GeocodeResult]]] = (
    collections.OrderedDict()
)

# Global 1 req/sec rate limiter for upstream Nominatim calls
_last_nominatim_call: float = 0.0
_nominatim_rate_lock = asyncio.Lock()


def clear_geocode_cache() -> None:
    """Clear in-memory geocode cache (primarily for unit tests)."""
    _GEOCODE_CACHE.clear()


async def _rate_limit_nominatim() -> None:
    """Ensure at least 1.0 second elapsed between consecutive upstream Nominatim requests."""
    global _last_nominatim_call
    async with _nominatim_rate_lock:
        now = time.monotonic()
        elapsed = now - _last_nominatim_call
        if elapsed < 1.0:
            await asyncio.sleep(1.0 - elapsed)
        _last_nominatim_call = time.monotonic()


async def geocode_location(
    query: str,
    client: httpx.AsyncClient | None = None,
) -> tuple[list[GeocodeResult], str | None]:
    """Search for locations (cities, districts, PIN codes) in India via Nominatim.

    Args:
        query: Location query string (2-100 characters).
        client: Optional injected httpx.AsyncClient for testing.

    Returns:
        tuple of (results, hint)
    Raises:
        HTTPException(503): When upstream Nominatim service fails or times out.
    """
    total_start = time.monotonic()
    clean_query = query.strip()
    cache_key = clean_query.lower()
    now_epoch = time.time()

    # 1. Check in-memory LRU cache
    if cache_key in _GEOCODE_CACHE:
        cached_time, cached_results = _GEOCODE_CACHE[cache_key]
        if now_epoch - cached_time < GEOCODE_CACHE_TTL:
            _GEOCODE_CACHE.move_to_end(cache_key)
            logger.info("Geocode search served from cache in %.4fs", time.monotonic() - total_start)
            if not cached_results:
                return (
                    [],
                    "No locations found for this query in India. Please check the spelling or PIN code.",
                )
            return cached_results, None
        else:
            del _GEOCODE_CACHE[cache_key]

    # 2. Enforce 1 req/sec rate limit
    await _rate_limit_nominatim()

    # 3. Upstream HTTP request
    manage_client = client is None
    active_client = (
        client if client is not None else httpx.AsyncClient(timeout=GEOCODE_TIMEOUT_SECONDS + 2.0)
    )

    raw_items: list[dict[str, Any]] | None = None
    try:
        response = await active_client.get(
            NOMINATIM_URL,
            params={
                "q": clean_query,
                "format": "json",
                "limit": 5,
                "countrycodes": "in",
            },
            headers={"User-Agent": USER_AGENT},
            timeout=GEOCODE_TIMEOUT_SECONDS,
        )
        duration = time.monotonic() - total_start
        if response.status_code == 200:
            try:
                data = response.json()
                if isinstance(data, list):
                    raw_items = data
                else:
                    logger.warning(
                        "Nominatim response is not a JSON list (duration=%.2fs)", duration
                    )
            except Exception:
                logger.warning("Nominatim response malformed JSON (duration=%.2fs)", duration)
        elif response.status_code in (429, 502, 503, 504):
            logger.warning(
                "Nominatim service unavailable status=%d (duration=%.2fs)",
                response.status_code,
                duration,
            )
        else:
            logger.warning(
                "Nominatim unexpected status=%d (duration=%.2fs)", response.status_code, duration
            )
    except httpx.TimeoutException:
        duration = time.monotonic() - total_start
        logger.warning("Nominatim request timed out after %.2fs", duration)
    except Exception as exc:
        duration = time.monotonic() - total_start
        logger.warning("Nominatim request error: %s (duration=%.2fs)", type(exc).__name__, duration)
    finally:
        if manage_client:
            await active_client.aclose()

    # 4. Handle upstream failure
    if raw_items is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Geocoding service is temporarily unavailable. Please retry or enter coordinates manually.",
        )

    # 5. Parse results
    results: list[GeocodeResult] = []
    for item in raw_items:
        display_name = item.get("display_name")
        lat_val = item.get("lat")
        lon_val = item.get("lon")
        if not display_name or lat_val is None or lon_val is None:
            continue
        try:
            results.append(
                GeocodeResult(
                    name=str(display_name).strip(),
                    lat=float(lat_val),
                    lon=float(lon_val),
                )
            )
        except (ValueError, TypeError):
            continue

    # 6. Save to LRU cache
    if len(_GEOCODE_CACHE) >= GEOCODE_MAX_ENTRIES:
        _GEOCODE_CACHE.popitem(last=False)
    _GEOCODE_CACHE[cache_key] = (now_epoch, results)

    duration = time.monotonic() - total_start
    logger.info(
        "Geocode search completed successfully: %d results found (duration=%.2fs)",
        len(results),
        duration,
    )

    if not results:
        return (
            [],
            "No locations found for this query in India. Please check the spelling or PIN code.",
        )

    return results, None
