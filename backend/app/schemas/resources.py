"""Resource and helpline schemas."""

from __future__ import annotations

from pydantic import BaseModel


class ResourceItem(BaseModel):
    """A self-care resource entry."""

    id: str
    category: str
    title: str
    body: str
    steps: list[str] | None = None
    url: str | None = None


class HelplineItem(BaseModel):
    """A helpline entry."""

    name: str
    number: str
    tel_link: str
    hours: str
    languages: str
    description: str
    last_verified: str | None = None
