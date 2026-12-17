# Sahhay Monitoring, Health Checks & Observability Guide

## 1. Monitoring Architecture
Sahhay uses lightweight, privacy-preserving observability built directly into the FastAPI backend and Docker Compose runtime without introducing external monitoring stacks or public metrics ports:
- **Container Runtime:** Docker `HEALTHCHECK`, `docker stats`, and `docker compose logs`.
- **Application Probes:** `/api/health` (legacy/Docker healthcheck contract), `/api/health/live` (liveness), `/api/health/ready` (readiness), and `/api/health/diagnostics` (non-sensitive diagnostics).
- **Structured HTTP Logging:** `RequestObservabilityMiddleware` logs `request_id`, `method`, `path`, `status`, and `latency_ms` (`X-Request-ID`, `X-Process-Time-Ms` headers) with zero request payloads, JWTs, or student messages.

## 2. Health Endpoint Definitions

| Endpoint | Purpose | Checks Performed | HTTP Status |
| :--- | :--- | :--- | :--- |
| `GET /api/health` (and `/health`) | Docker `HEALTHCHECK` & subsystem summary | App SQLite (`SELECT 1`, 2s timeout), encryption active, `MuRIL-MLPClassifier` & emotion modes (exact 5-key contract) | `200` |
| `GET /api/health/live` | Liveness probe | FastAPI event loop responsiveness (`{"status": "alive"}`) | `200` |
| `GET /api/health/ready` | Readiness probe | App DB (`ok`), encryption (`active`), MLflow tracking store (read-only `SELECT 1`), MuRIL `ready` (`mode != "loading"`) | `200` / `503` |
| `GET /api/health/diagnostics` | Operational diagnostics | DB, encryption, MLflow store, MuRIL `load_duration_ms` / `load_error` / `inference_count` / `inference_error_count`, root `disk_free_percent` | `200` |

## 3. Database, MLflow & MuRIL Diagnostics
- **Application DB (`sahhay_app_db`):** Checked via bounded `SELECT 1` (`2.0s` timeout); errors are sanitized as `"error"` in API responses.
- **MLflow Tracking (`mlflow_data`):** Checked read-only (`file:...?mode=ro`, `1.0s` timeout) via `_check_mlflow_tracking()` without modifying `mlflow.db` or exposing host paths.
- **MuRIL Model (`distress.py`):** Tracks `_load_duration_ms`, `_load_error`, `_inference_count`, `_inference_error_count`, and artifact availability without reloading weights or running inference on health requests.

## 4. Resource Monitoring & Operational Commands
- **Live Container CPU / Memory / PIDs:** `docker stats --no-stream sahhay-backend` (limits: `2.0` CPUs, `3g` RAM, `256` PIDs).
- **Disk Usage:** `df -h /mnt/c /mnt/d` and `docker system df`.
- **Health & Readiness:** `curl -fsS http://127.0.0.1:8000/api/health/ready`
- **Privacy-Safe Logs:** `docker compose logs --tail=100 backend`

## 5. Implemented vs. Recommended Capabilities
- **Implemented:** `/api/health`, `/api/health/live`, `/api/health/ready`, `/api/health/diagnostics`, `X-Request-ID` correlation, MuRIL load/inference counters, read-only MLflow SQLite probe, Docker `HEALTHCHECK`, and resource limits.
- **Recommended for Future Production Host:** Reverse-proxy access logs + TLS cert expiry monitoring, host disk-space alerting (`<15%` free), and scheduled cron backups of `sahhay_app_db` and `mlflow_data` (no full Prometheus/Grafana stack required for single-node deployment).
