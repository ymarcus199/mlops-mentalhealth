"""Phase 27 monitoring, Prometheus /metrics, metric privacy, and alert config tests."""

from __future__ import annotations

from pathlib import Path

from fastapi import status
import pytest
import yaml

from app.config import get_settings
from app.metrics import record_muril_inference


@pytest.mark.asyncio
async def test_metrics_endpoint_exposes_bounded_api_and_muril_metrics(client) -> None:
    """GET /metrics returns Prometheus text format with API, MuRIL, DB, and disk metrics."""
    record_muril_inference(True, 0.042, offline=True)
    health_res = await client.get("/api/health/live")
    assert health_res.status_code == status.HTTP_200_OK

    res = await client.get("/metrics")
    assert res.status_code == status.HTTP_200_OK
    assert "text/plain" in res.headers.get("content-type", "")
    body = res.text

    for metric_name in (
        "sahhay_http_requests_in_flight",
        "sahhay_http_requests_total",
        "sahhay_http_request_duration_seconds_bucket",
        "sahhay_muril_model_loaded",
        "sahhay_muril_offline_mode",
        "sahhay_muril_model_load_duration_seconds",
        "sahhay_muril_model_load_failures_total",
        "sahhay_muril_inference_total",
        "sahhay_muril_inference_duration_seconds_bucket",
        "sahhay_database_up 1",
        "sahhay_mlflow_up",
        "sahhay_disk_free_percent",
    ):
        assert metric_name in body


@pytest.mark.asyncio
async def test_metrics_never_leak_pii_secrets_or_unbounded_paths(
    client, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Student messages, emails, secrets, and raw unmatched URLs never enter /metrics."""
    monkeypatch.setattr("app.routers.auth.limiter.enabled", False)
    email = "student_metrics_priv@example.com"
    secret_msg = "UNIQUE_STUDENT_METRICS_MSG_8821"

    reg = await client.post(
        "/api/auth/register",
        json={"email": email, "password": "Password123!", "language": "en"},
    )
    assert reg.status_code == status.HTTP_201_CREATED
    token = reg.json()["access_token"]
    user_id = reg.json()["user_id"]

    await client.post(
        "/api/chat/message",
        headers={"Authorization": f"Bearer {token}"},
        json={"content": secret_msg},
    )
    await client.get("/api/nonexistent/secret-probe-999")

    metrics_body = (await client.get("/metrics")).text
    assert email not in metrics_body
    assert secret_msg not in metrics_body
    assert user_id not in metrics_body
    assert "secret-probe-999" not in metrics_body
    assert 'route="unmatched"' in metrics_body
    assert get_settings().jwt_secret not in metrics_body
    assert get_settings().encryption_key not in metrics_body


def test_prometheus_and_alert_rules_valid_yaml() -> None:
    """Prometheus scrape config and all 12 alert rules parse cleanly."""
    repo_root = Path(__file__).resolve().parents[2]
    prom = yaml.safe_load((repo_root / "deploy/monitoring/prometheus.yml").read_text(encoding="utf-8"))
    alerts = yaml.safe_load((repo_root / "deploy/monitoring/alerts.yml").read_text(encoding="utf-8"))

    assert prom["scrape_configs"][0]["metrics_path"] == "/metrics"
    rules = alerts["groups"][0]["rules"]
    assert len(rules) >= 12
    for rule in rules:
        assert rule["alert"]
        assert rule["expr"]
        assert rule["labels"]["severity"] in {"critical", "warning"}
