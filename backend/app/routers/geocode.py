"""Forward geocoding router using OpenStreetMap Nominatim."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.deps import get_current_user
from app.models.user import User
from app.schemas.hospitals import GeocodeResponse
from app.services.geocode import geocode_location

router = APIRouter(prefix="/geocode", tags=["geocode"])
limiter = Limiter(key_func=get_remote_address)


@router.get("", response_model=GeocodeResponse)
@limiter.limit("10/minute")
async def forward_geocode(
    request: Request,
    q: str = Query(
        ...,
        min_length=2,
        max_length=100,
        description="Location search query (e.g. Bengaluru, New Delhi, 560001)",
    ),
    current_user: User = Depends(get_current_user),
) -> GeocodeResponse:
    """Geocode an Indian city, district, or PIN code into latitude and longitude.

    Strictly rate limited to comply with Nominatim usage policy.
    Privacy guarantee: search queries are never logged or persisted.
    """
    results, hint = await geocode_location(query=q)
    return GeocodeResponse(
        results=results,
        count=len(results),
        hint=hint,
    )
