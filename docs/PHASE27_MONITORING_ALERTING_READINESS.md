# Phase 27 — HTTPS, Production Monitoring & Alerting

**Project:** Sahhay — MLOps Mental Health Support System
**Repository:** `D:\mlops-mentalhealth`
**Branch:** `develop`
**Baseline HEAD:** `bb3aaa70d933b3798dfc6da5e65df69230913947`
**Final Decision:** **PASS WITH WARNINGS** *(Local API/MuRIL `/metrics`, privacy protections, Prometheus/alert configs, and Docker runtime checks passed; live VPS, Prometheus scraping, and HTTPS/TLS certificate checks remain **BLOCKED** pending VPS & domain provisioning.)*

---

## 1. Existing Monitoring Audit

- **Already present:** `/api/health`, `/api/health/live`, `/api/health/ready`, `/api/health/diagnostics` (`backend/app/routers/health.py`), `RequestObservabilityMiddleware` (`backend/app/main.py`), Docker `HEALTHCHECK`, and host backup scripts (`scripts/backup_sahhay.sh`, `scripts/verify_sahhay_backup.sh`).
- **Missing before Phase 27:** Prometheus `/metrics` exposition endpoint, bounded API latency/status histograms, MuRIL inference latency/load-failure metrics, Prometheus scrape/alert configs, and Grafana dashboard template.

---

## 2. Process-Local Metric Limitations

- In-memory counters (`_inference_count`, `_http_requests_total`, etc.) reset to `0` whenever the backend container restarts or is recreated.
- Persistent time-series storage requires Prometheus scraping `/metrics` into the `prometheus_data` volume (`15d` retention) so latency, error-rate, and availability trends survive container restarts.

---

## 3. Monitoring Architecture & Prometheus/Grafana Decision

- **Zero-dependency backend `/metrics` (`backend/app/metrics.py`):** Exposes Prometheus `0.0.4` text format at `GET /metrics` without adding third-party Python dependencies.
- **Internal-only access:** `backend` binds strictly to `127.0.0.1:8000`; `deploy/Caddyfile` blocks `/metrics`, `/api/health/diagnostics`, and `/health/diagnostics` with `403`.
- **Optional Prometheus profile (`deploy/docker-compose.prod.yml`):** Added `prometheus` (`prom/prometheus:v2.55.1`) under `profiles: ["monitoring"]` bound to `127.0.0.1:9090:9090` (`read_only: true`, `no-new-privileges:true`, `cap_drop: [ALL]`, `cpus: "0.5"`, `mem_limit: 512m`, `pids_limit: 64`, persistent `prometheus_data`). Kept optional so a `4 GB` minimum VPS runs `backend` + `caddy` cleanly, while an `8 GB` VPS can enable `--profile monitoring`.
- **Grafana:** Provided as a 9-panel importable dashboard (`deploy/monitoring/grafana-dashboard.json`, labeled `synthetic-preview` until VPS provisioning) without adding an extra always-on Grafana container by default.
- **No Docker socket exposure:** Neither `backend` nor `prometheus` mounts `/var/run/docker.sock`.

---

## 4. API & MuRIL Observability

- **API metrics (`RequestObservabilityMiddleware`):** `sahhay_http_requests_in_flight`, `sahhay_http_requests_total{method,route,status_class}`, `sahhay_http_request_duration_seconds`. Unmatched URLs normalize to `route="unmatched"` to prevent unbounded cardinality.
- **MuRIL metrics (`backend/app/services/distress.py`):** `sahhay_muril_model_loaded{model_name,mode}`, `sahhay_muril_offline_mode`, `sahhay_muril_model_load_duration_seconds`, `sahhay_muril_model_load_failures_total`, `sahhay_muril_inference_total{outcome,offline}`, `sahhay_muril_inference_duration_seconds`.
- **Subsystem gauges:** `sahhay_database_up`, `sahhay_mlflow_up`, `sahhay_disk_free_percent`.

---

## 5. Alert Definitions (`deploy/monitoring/alerts.yml`)

All 12 alerts validated in `test_prometheus_and_alert_rules_valid_yaml`:
1. `SahhayApiUnavailable` (`up == 0`, `1m`, `critical`, human: `true`)
2. `SahhayElevated5xxRate` (`5xx > 5%`, `5m`, `critical`, human: `true`)
3. `SahhayHighRequestLatency` (`p95 > 2.5s`, `5m`, `warning`, human: `true`)
4. `SahhayMurilModelUnavailable` (`sahhay_muril_model_loaded == 0`, `2m`, `critical`, human: `true`)
5. `SahhayMurilInferenceFailures` (`error > 3 in 5m`, `2m`, `warning`, human: `true`)
6. `SahhayDatabaseUnavailable` (`sahhay_database_up == 0`, `1m`, `critical`, human: `true`)
7. `SahhayMlflowUnavailable` (`sahhay_mlflow_up == 0`, `5m`, `warning`, human: `true`)
8. `SahhayLowDiskSpace` (`disk_free_percent < 15`, `5m`, `critical`, human: `true`)
9. `SahhayHighCpuUsage` (`> 1.8 cores`, `10m`, `warning`, human: `false`)
10. `SahhayHighMemoryUsage` (`> 85% of 3 GiB`, `5m`, `warning`, human: `true`)
11. `SahhayBackupFailure` (`> 26h since last backup`, `15m`, `critical`, human: `true`)
12. `SahhayTlsCertificateExpiringSoon` (`< 14d remaining`, `1h`, `warning`, human: `true`)

*(No external alert notification receivers are connected yet.)*

---

## 6. HTTPS Readiness (`deploy/Caddyfile`)

- `deploy/Caddyfile` configures automatic HTTPS, HTTP->HTTPS redirect, security headers, `max_size 1MB`, and `403` blocks on `/metrics` and diagnostics endpoints.
- **Live TLS verification:** **BLOCKED** (no public domain, DNS, or VPS provisioned yet; valid Caddyfile syntax does not prove live TLS).

---

## 7. Privacy Verification & Test Results

- **Privacy tests (`backend/tests/test_monitoring_metrics.py`):** Verified student messages, emails, user IDs, raw unmatched URLs, `JWT_SECRET`, and `ENCRYPTION_KEY` never appear in `/metrics`.
- **Automated checks (local):**
  - YAML syntax (`9/9` files including `prometheus.yml` and `alerts.yml`): `YAML_OK` (`exit 0`)
  - `pip check` & `ruff check --select E9,F63,F7,F82`: `PIP_CHECK=0`, `RUFF_CRIT=0`
  - `scripts/verify_versioning.py`: `VERIFY_VER=0`
  - `pytest -q -rs`: **`152 passed, 2 warnings in 68.66s`** (`PYTEST_RC=0`)
  - Compose validation (dev, prod, and `--profile monitoring`): `COMPOSE_MON_OK` (`exit 0`)
  - Trivy config scan (`CRITICAL,HIGH`): `TRIVY_CFG_OK` (`0` misconfigurations)
  - Docker runtime regression (`verify_docker_runtime.sh`) + live container `/metrics`: `PRIVACY_CHECK=PASS`, `sahhay_muril_model_loaded{model_name="MuRIL-MLPClassifier",mode="trained"} 1`, `sahhay_database_up 1`, `sahhay_mlflow_up 1`, `sahhay_disk_free_percent 91.39`.

---

## 8. Changed Files & Infrastructure Blockers

- **Added (5):** `backend/app/metrics.py`, `backend/tests/test_monitoring_metrics.py`, `deploy/monitoring/prometheus.yml`, `deploy/monitoring/alerts.yml`, `deploy/monitoring/grafana-dashboard.json` (plus `docs/PHASE27_MONITORING_ALERTING_READINESS.md`)
- **Modified (5):** `backend/app/main.py`, `backend/app/routers/__init__.py`, `backend/app/routers/health.py`, `backend/app/services/distress.py`, `deploy/Caddyfile`, `deploy/docker-compose.prod.yml` (6 modified files)
- **Blockers for live monitoring:** No VPS provisioned, no public domain/DNS, no Alertmanager/notification target configured.

---

## 9. Future Production Activation Instructions

On an authorized `8 GB+` VPS after `backend` + `caddy` are running:
1. Start Prometheus profile: `docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml --env-file deploy/.env.production --profile monitoring up -d`.
2. Verify `http://127.0.0.1:9090/targets` and `/alerts` via SSH tunnel (`ssh -L 9090:127.0.0.1:9090 ...`) — never expose port `9090` publicly.
3. Verify external `https://<domain>/metrics` and `https://<domain>/api/health/diagnostics` return HTTP `403`.
