"""Hospital search and geocoding schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class HospitalResult(BaseModel):
    """A nearby hospital or psychiatric facility result."""

    name: str
    address: str | None = None
    phone: str | None = None
    lat: float
    lon: float
    distance_km: float
    type: Literal["hospital", "psychiatric"]
    directions_url: str


class HospitalSearchResponse(BaseModel):
    """Hospital search response."""

    results: list[HospitalResult] = Field(default_factory=list)
    count: int = 0
    hint: str | None = None
    message: str | None = None


class GeocodeResult(BaseModel):
    """Forward geocoding result."""

    name: str
    lat: float
    lon: float


class GeocodeResponse(BaseModel):
    """Geocoding response for location queries."""

    results: list[GeocodeResult] = Field(default_factory=list)
    count: int = 0
    hint: str | None = None
    message: str | None = None
