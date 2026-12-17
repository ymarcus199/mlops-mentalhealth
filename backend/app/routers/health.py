"""Health and diagnostic status router."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.deps import get_db
from app.services.distress import get_distress_mode, get_distress_status
from app.services.emotion import get_emotion_mode, get_emotion_status

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
async def health_check(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Return backend health, database connectivity, and active subsystem modes."""
    settings = get_settings()

    # 1. Database check
    db_status = "ok"
    try:
        await db.execute(text("SELECT 1"))
    except Exception as exc:
        db_status = f"error: {exc}"

    # 2. Encryption check
    encryption_status = "active" if bool(settings.encryption_key) else "unconfigured"

    # 3. Dynamic ML subsystem status with per-classifier loading status & timestamps
    distress_info = get_distress_status()
    emotion_info = get_emotion_status()

    ml_status = {
        "distress": {
            "mode": distress_info["mode"],
            "model_name": distress_info["model_name"],
            "timestamp": distress_info["timestamp"],
        },
        "emotion": {
            "mode": emotion_info["mode"],
            "model_name": emotion_info["model_name"],
            "timestamp": emotion_info["timestamp"],
        },
        "distress_mode": get_distress_mode(),
        "emotion_mode": get_emotion_mode(),
        "active_encoder": "google/muril-base-cased (fallback target)",
    }

    return {
        "status": "healthy" if db_status == "ok" else "degraded",
        "database": db_status,
        "encryption": encryption_status,
        "environment": settings.environment,
        "ml": ml_status,
    }
