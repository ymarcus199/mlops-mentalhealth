"""Manual real-point live check script for hospital finder and geocoding services.

Performs live OpenStreetMap Overpass and Nominatim queries for:
1. Bengaluru (12.9716, 77.5946) - 5 km radius
2. Delhi (28.6139, 77.2090) - 5 km radius
3. Geocode forward queries for 'Bengaluru' and 'New Delhi'

Usage:
    python backend/scripts/check_hospitals_live.py
"""

from __future__ import annotations

import asyncio
import os
import sys
import time
from pathlib import Path

# Ensure backend root is on sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

# Set test/dev env vars if not set
os.environ.setdefault("ENVIRONMENT", "development")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("JWT_SECRET", "dev-jwt-secret-key-32-chars-long-minimum!!")
os.environ.setdefault("ENCRYPTION_KEY", "cwR9V4k7yM1Xv5p0uL8qZ3bN2jA6dF9hG1eT4rY7uI0=")

from app.services.geocode import geocode_location  # noqa: E402
from app.services.hospitals import search_nearby_hospitals  # noqa: E402


async def run_live_check() -> None:
    print("=" * 70)
    print("  MANN SAATHI - HOSPITAL FINDER & GEOCODING LIVE CHECK")
    print("=" * 70)

    # 1. Check Bengaluru
    print("\n[1] Checking Bengaluru (12.9716, 77.5946) within 5000m radius...")
    t0 = time.monotonic()
    try:
        results, hint = await search_nearby_hospitals(12.9716, 77.5946, radius=5000)
        dt = time.monotonic() - t0
        print(f"    Status: Success ({len(results)} facilities found in {dt:.2f}s)")
        if hint:
            print(f"    Hint: {hint}")
        for i, h in enumerate(results[:5], 1):
            phone_str = f" | Phone: {h.phone}" if h.phone else ""
            addr_str = f" | Addr: {h.address}" if h.address else ""
            print(f"    {i}. [{h.type.upper()}] {h.name} ({h.distance_km} km){phone_str}{addr_str}")
            print(f"       Directions: {h.directions_url}")
    except Exception as exc:
        dt = time.monotonic() - t0
        print(f"    Failed in {dt:.2f}s: {exc}")

    # 2. Check Delhi
    print("\n[2] Checking New Delhi (28.6139, 77.2090) within 5000m radius...")
    t0 = time.monotonic()
    try:
        results, hint = await search_nearby_hospitals(28.6139, 77.2090, radius=5000)
        dt = time.monotonic() - t0
        print(f"    Status: Success ({len(results)} facilities found in {dt:.2f}s)")
        if hint:
            print(f"    Hint: {hint}")
        for i, h in enumerate(results[:5], 1):
            phone_str = f" | Phone: {h.phone}" if h.phone else ""
            addr_str = f" | Addr: {h.address}" if h.address else ""
            print(f"    {i}. [{h.type.upper()}] {h.name} ({h.distance_km} km){phone_str}{addr_str}")
            print(f"       Directions: {h.directions_url}")
    except Exception as exc:
        dt = time.monotonic() - t0
        print(f"    Failed in {dt:.2f}s: {exc}")

    # 3. Geocode Bengaluru
    print("\n[3] Forward geocoding query 'Bengaluru'...")
    t0 = time.monotonic()
    try:
        results, hint = await geocode_location("Bengaluru")
        dt = time.monotonic() - t0
        print(f"    Status: Success ({len(results)} locations found in {dt:.2f}s)")
        if hint:
            print(f"    Hint: {hint}")
        for i, g in enumerate(results[:3], 1):
            print(f"    {i}. {g.name} -> (lat: {g.lat:.4f}, lon: {g.lon:.4f})")
    except Exception as exc:
        dt = time.monotonic() - t0
        print(f"    Failed in {dt:.2f}s: {exc}")

    # 4. Geocode New Delhi
    print("\n[4] Forward geocoding query 'New Delhi'...")
    t0 = time.monotonic()
    try:
        results, hint = await geocode_location("New Delhi")
        dt = time.monotonic() - t0
        print(f"    Status: Success ({len(results)} locations found in {dt:.2f}s)")
        if hint:
            print(f"    Hint: {hint}")
        for i, g in enumerate(results[:3], 1):
            print(f"    {i}. {g.name} -> (lat: {g.lat:.4f}, lon: {g.lon:.4f})")
    except Exception as exc:
        dt = time.monotonic() - t0
        print(f"    Failed in {dt:.2f}s: {exc}")

    print("\n" + "=" * 70)
    print("  LIVE CHECK COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(run_live_check())
