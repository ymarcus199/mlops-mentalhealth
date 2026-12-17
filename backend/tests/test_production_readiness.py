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
