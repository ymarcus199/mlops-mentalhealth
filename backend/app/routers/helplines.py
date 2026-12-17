"""Helplines router: verified crisis and psychosocial emergency contact numbers."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, Query

from app.schemas.resources import HelplineItem

router = APIRouter(prefix="/helplines", tags=["helplines"])
_DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@router.get("", response_model=list[HelplineItem])
async def list_helplines(
    lang: str = Query("en", pattern=r"^(en|hi|kn)$"),
) -> list[HelplineItem]:
    """Return verified national and state mental health helpline numbers.

    Strict constraint: only the helplines listed in SPEC.md section 7 are returned.
    """
    filepath = _DATA_DIR / "helplines.json"
    if not filepath.exists():
        return []

    try:
        with open(filepath, encoding="utf-8") as f:
            raw_data = json.load(f)
    except Exception:
        return []

    items = []
    for h in raw_data:
        # Handle either string or multilingual dict fields
        name = h["name"][lang] if isinstance(h["name"], dict) else h["name"]
        description = (
            h["description"][lang] if isinstance(h["description"], dict) else h["description"]
        )
        hours = h["hours"][lang] if isinstance(h.get("hours"), dict) else h.get("hours", "24/7")
        languages = (
            h["languages"][lang]
            if isinstance(h.get("languages"), dict)
            else h.get("languages", "All")
        )

        items.append(
            HelplineItem(
                name=name,
                number=h["number"],
                tel_link=h["tel_link"],
                hours=hours,
                languages=languages,
                description=description,
                last_verified=h.get("last_verified"),
            )
        )
    return items
