"""Health, liveness, readiness, and non-sensitive operational diagnostics router."""

from __future__ import annotations

import asyncio
import logging
import os
import shutil
import sqlite3
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse, PlainTextResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.deps import get_db
from app.metrics import render_prometheus_metrics
from app.services.distress import (
    get_distress_diagnostics,
    get_distress_mode,
    get_distress_status,
)
from app.services.emotion import get_emotion_mode, get_emotion_status

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/health", tags=["health"])
metrics_router = APIRouter(tags=["metrics"])


async def _check_app_db(db: AsyncSession) -> str:
    """Run a lightweight connectivity check with bounded timeout."""
    try:
        await asyncio.wait_for(db.execute(text("SELECT 1")), timeout=2.0)
        return "ok"
    except Exception as exc:
        logger.warning("Application database health check failed (%s)", type(exc).__name__)
        return "error"


def _check_mlflow_tracking() -> str:
    """Check MLflow tracking store connectivity read-only without exposing paths."""
    uri = os.environ.get("MLFLOW_TRACKING_URI", "").strip()
    if not uri:
        return "not_configured"
    if not uri.startswith("sqlite:///"):
        return "configured"
    raw_path = uri[len("sqlite:///") :]
    db_path = Path(raw_path)
    if not db_path.is_file():
        return "unavailable"
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=1.0)
        try:
            conn.execute("SELECT 1").fetchone()
        finally:
            conn.close()
        return "ok"
    except Exception as exc:
        logger.warning("MLflow tracking store check failed (%s)", type(exc).__name__)
        return "error"


@router.get("")
async def health_check(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Return backend health, database connectivity, and active subsystem modes."""
    settings = get_settings()
    db_status = await _check_app_db(db)
    encryption_status = "active" if bool(settings.encryption_key) else "unconfigured"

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


@router.get("/live")
async def liveness_check() -> dict[str, str]:
    """Lightweight liveness probe confirming the FastAPI event loop is responsive."""
    return {"status": "alive"}


@router.get("/ready")
async def readiness_check(db: AsyncSession = Depends(get_db)) -> JSONResponse:
    """Readiness probe checking DB, encryption, MLflow store, and MuRIL state."""
    settings = get_settings()
    db_status = await _check_app_db(db)
    encryption_status = "active" if bool(settings.encryption_key) else "unconfigured"
    mlflow_status = _check_mlflow_tracking()
    distress_diag = get_distress_diagnostics()

    is_ready = (
        db_status == "ok"
        and encryption_status == "active"
        and bool(distress_diag["ready"])
    )
    payload = {
        "status": "ready" if is_ready else "not_ready",
        "checks": {
            "database": db_status,
            "encryption": encryption_status,
            "mlflow": mlflow_status,
            "distress_model": {
                "mode": distress_diag["mode"],
                "model_name": distress_diag["model_name"],
                "ready": distress_diag["ready"],
                "artifact_available": distress_diag["artifact_available"],
            },
        },
    }
    return JSONResponse(
        content=payload,
        status_code=status.HTTP_200_OK if is_ready else status.HTTP_503_SERVICE_UNAVAILABLE,
    )


@router.get("/diagnostics")
async def diagnostics_check(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Return non-sensitive operational diagnostics (no secrets, paths, or user data)."""
    settings = get_settings()
    db_status = await _check_app_db(db)
    mlflow_status = _check_mlflow_tracking()
    distress_diag = get_distress_diagnostics()
    usage = shutil.disk_usage("/")
    disk_free_pct = round((usage.free / usage.total) * 100.0, 2) if usage.total else 0.0

    return {
        "environment": settings.environment,
        "database": db_status,
        "encryption": "active" if bool(settings.encryption_key) else "unconfigured",
        "mlflow": mlflow_status,
        "distress_model": distress_diag,
        "disk_free_percent": disk_free_pct,
    }


@metrics_router.get("/metrics", response_class=PlainTextResponse)
async def prometheus_metrics(db: AsyncSession = Depends(get_db)) -> PlainTextResponse:
    """Expose bounded-cardinality Prometheus metrics (no PII or secrets)."""
    db_status = await _check_app_db(db)
    mlflow_status = _check_mlflow_tracking()
    distress_diag = get_distress_diagnostics()
    usage = shutil.disk_usage("/")
    disk_free_pct = round((usage.free / usage.total) * 100.0, 2) if usage.total else 0.0
    body = render_prometheus_metrics(
        db_ok=db_status == "ok",
        mlflow_ok=mlflow_status == "ok",
        disk_free_pct=disk_free_pct,
        distress_diag=distress_diag,
    )
    return PlainTextResponse(
        content=body,
        media_type="text/plain; version=0.0.4; charset=utf-8",
    )
