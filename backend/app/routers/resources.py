"""Resources router: mental health self-care tools, exercises, and guides."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, Query

from app.schemas.resources import ResourceItem

router = APIRouter(prefix="/resources", tags=["resources"])
_DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@router.get("", response_model=list[ResourceItem])
async def list_resources(
    lang: str = Query("en", pattern=r"^(en|hi|kn)$"),
    category: str | None = None,
) -> list[ResourceItem]:
    """Retrieve categorized self-care and mental health resources."""
    filepath = _DATA_DIR / f"resources_{lang}.json"
    if not filepath.exists():
        filepath = _DATA_DIR / "resources_en.json"

    if not filepath.exists():
        return []

    try:
        with open(filepath, encoding="utf-8") as f:
            raw_data = json.load(f)
    except Exception:
        return []

    items = [
        ResourceItem(
            id=item["id"],
            category=item["category"],
            title=item["title"],
            body=item["body"],
            steps=item.get("steps"),
            url=item.get("url"),
        )
        for item in raw_data
    ]

    if category:
        items = [i for i in items if i.category.lower() == category.lower()]

    return items
