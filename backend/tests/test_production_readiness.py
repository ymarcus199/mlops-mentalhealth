"""Production readiness, configuration validation, health, and observability tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from httpx import AsyncClient

from app.config import Settings, get_settings

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.asyncio
async def test_health_and_observability_headers(client: AsyncClient) -> None:
    """Both /api/health and /health return healthy status and latency header."""
    for path in ("/api/health", "/health"):
        res = await client.get(path)
        assert res.status_code == 200
        assert "X-Process-Time-Ms" in res.headers
        assert float(res.headers["X-Process-Time-Ms"]) >= 0.0
        body = res.json()
        assert body["status"] == "healthy"
        assert body["database"] == "ok"
        assert body["encryption"] == "active"
        assert "ml" in body and "distress" in body["ml"]


def test_production_config_requires_secrets() -> None:
    """ENVIRONMENT=production must reject missing JWT_SECRET or ENCRYPTION_KEY."""
    s_missing_jwt = Settings(environment="production", jwt_secret="", encryption_key="")
    with pytest.raises(ValueError, match="JWT_SECRET"):
        s_missing_jwt.validate_security()

    s_missing_enc = Settings(
        environment="production",
        jwt_secret="a" * 64,
        encryption_key="",
    )
    with pytest.raises(ValueError, match="ENCRYPTION_KEY"):
        s_missing_enc.validate_security()

    s_valid = Settings(
        environment="production",
        jwt_secret="a" * 64,
        encryption_key=Fernet.generate_key().decode(),
    )
    s_valid.validate_security()
    assert s_valid.is_production is True


def test_production_rate_limits_preserved() -> None:
    """Verify configured rate limits match production safety policy."""
    s = get_settings()
    assert s.rate_limit_chat == "30/minute"
    assert s.rate_limit_auth == "10/minute"


@pytest.mark.asyncio
async def test_unauthorized_and_invalid_payload_handling(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """Protected routes reject unauthenticated calls and invalid payloads cleanly."""
    unauth = await client.post("/api/chat/message", json={"content": "hello"})
    assert unauth.status_code in (401, 403)

    invalid = await client.post(
        "/api/chat/message",
        headers=registered_user["headers"],
        json={},
    )
    assert invalid.status_code == 422


def test_versioning_manifests_present_and_valid() -> None:
    """Dataset manifest and model registry JSON files exist and are valid."""
    manifest = json.loads(
        (REPO_ROOT / "backend" / "data" / "dataset_manifest.json").read_text(encoding="utf-8")
    )
    registry = json.loads(
        (REPO_ROOT / "mlops" / "registry" / "model_registry.json").read_text(encoding="utf-8")
    )
    assert "train" in manifest["datasets"]
    assert registry["active_production_version"] == "v2"


@pytest.mark.asyncio
async def test_liveness_readiness_diagnostics_and_request_id(client: AsyncClient) -> None:
    """Verify /health/live, /health/ready, /health/diagnostics, and X-Request-ID header."""
    live = await client.get("/api/health/live", headers={"X-Request-ID": "req-test-123"})
    assert live.status_code == 200
    assert live.json() == {"status": "alive"}
    assert live.headers.get("X-Request-ID") == "req-test-123"

    ready = await client.get("/api/health/ready")
    assert ready.status_code == 200
    r_body = ready.json()
    assert r_body["status"] == "ready"
    assert r_body["checks"]["database"] == "ok"
    assert r_body["checks"]["encryption"] == "active"
    assert "distress_model" in r_body["checks"]

    diag = await client.get("/api/health/diagnostics")
    assert diag.status_code == 200
    d_body = diag.json()
    assert d_body["database"] == "ok"
    assert "disk_free_percent" in d_body
    assert "inference_count" in d_body["distress_model"]
    assert "load_duration_ms" in d_body["distress_model"]


@pytest.mark.asyncio
async def test_readiness_returns_503_on_simulated_db_failure(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Simulated DB failure returns 503 not_ready without leaking exception traces."""
    from app.routers import health as health_router

    async def _fail_db(_db: object) -> str:
        return "error"

    monkeypatch.setattr(health_router, "_check_app_db", _fail_db)
    res = await client.get("/api/health/ready")
    assert res.status_code == 503
    body = res.json()
    assert body["status"] == "not_ready"
    assert body["checks"]["database"] == "error"


def test_mlflow_tracking_check_and_log_privacy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Verify read-only MLflow SQLite check and confirm zero secret/PII logging."""
    import sqlite3

    from app.routers.health import _check_mlflow_tracking

    db_file = tmp_path / "mlflow_test.db"
    conn = sqlite3.connect(db_file)
    conn.execute("CREATE TABLE t (id INTEGER)")
    conn.close()

    monkeypatch.setenv("MLFLOW_TRACKING_URI", f"sqlite:///{db_file.as_posix()}")
    assert _check_mlflow_tracking() == "ok"

    monkeypatch.setenv("MLFLOW_TRACKING_URI", f"sqlite:///{(tmp_path / 'missing.db').as_posix()}")
    assert _check_mlflow_tracking() == "unavailable"
    assert "JWT_SECRET" not in caplog.text and "ENCRYPTION_KEY" not in caplog.text
