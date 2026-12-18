# Final MLOps Architecture

```
[Client / Browser] --HTTPS(443)--> [Caddy 2.8-alpine]
                                      |-- blocks /metrics, /api/health/diagnostics (403)
                                      v (http://backend:8000)
                                 [FastAPI + MuRIL Backend (UID 10001, read_only)]
                                      |-- [sahhay_app_db] (SQLite + Fernet)
                                      |-- [hf_cache] (google/muril-base-cased, HF_HUB_OFFLINE=1)
                                      |-- [muril_calibrated_v2:ro] (MLPClassifier, SHA-256 verified)
                                      |-- [mlflow_data] (mlflow.db) + [mlflow_artifacts]
                                      v (/metrics, internal Docker network)
                                 [Prometheus (profile: monitoring, 127.0.0.1:9090)]
```

## Key Components
- **CI/CD:** `.github/workflows/ci.yml` (PR/push validation + Trivy + SBOM), `release-validate.yml`, `publish-ghcr.yml` (immutable `sha-${GITHUB_SHA}` + `@sha256:`), `deploy.yml` (manual gate).
- **Backup & DR:** `backend/scripts/encrypted_backup.py` (`AES-256-GCM` + SQLite Online Backup API) + `scripts/dr/` isolated recovery suite.
