"""Hospital proximity search router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.deps import get_current_user
from app.models.user import User
from app.schemas.hospitals import HospitalSearchResponse
from app.services.hospitals import search_nearby_hospitals

router = APIRouter(prefix="/hospitals", tags=["hospitals"])
limiter = Limiter(key_func=get_remote_address)


@router.get("", response_model=HospitalSearchResponse)
@limiter.limit("20/minute")
async def find_nearby_hospitals(
    request: Request,
    lat: float = Query(..., ge=-90.0, le=90.0, description="Latitude in range [-90, 90]"),
    lon: float = Query(..., ge=-180.0, le=180.0, description="Longitude in range [-180, 180]"),
    radius: int = Query(5000, ge=500, le=25000, description="Search radius in meters [500, 25000]"),
    current_user: User = Depends(get_current_user),
) -> HospitalSearchResponse:
    """Find nearby mental health hospitals and clinics within specified radius (in meters).

    Privacy guarantee: coordinates are never saved to the database and never logged.
    """
    results, hint = await search_nearby_hospitals(lat=lat, lon=lon, radius=radius)
    return HospitalSearchResponse(
        results=results,
        count=len(results),
        hint=hint,
    )
