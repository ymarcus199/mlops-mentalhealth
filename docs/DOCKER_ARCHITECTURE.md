# Sahhay Docker Architecture

## 1. Architecture Diagram
```mermaid
flowchart LR
    Client["Client Browser / HTTPS"] -->|"443 (Prod TLS)"| Caddy["sahhay-caddy (caddy:2.8-alpine)"]
    Caddy -->|"http://backend:8000 (Compose DNS)"| Backend["sahhay-backend (UID 10001)"]
    DevProxy["Vite Dev Proxy / Localhost"] -->|"127.0.0.1:8000"| Backend
    Backend -->|":rw"| AppDB[("sahhay_app_db\n/app/data_db")]
    Backend -->|":rw"| MLflowDB[("mlflow_data\n/app/mlflow_data")]
    Backend -->|":rw"| MLflowArt[("mlflow_artifacts\n/app/mlruns")]
    Backend -->|":rw / :ro"| HFCache[("hf_cache\n/app/.cache/huggingface")]
    Backend -->|":ro"| Model[("muril_calibrated_v2\n/app/models/muril_calibrated_v2")]
    Backend -->|":ro"| Hist[("backend/mlruns\n/app/backend/mlruns")]
```

## 2. Development vs. Production Architecture
- **Development (`docker-compose.yml`):** Single `backend` service (`mlops-mentalhealth-backend:latest`, `python:3.12-slim`, `10.4GB`), bound to `127.0.0.1:8000:8000`, `stop_grace_period: 30s`, `no-new-privileges:true`, `cap_drop: ["ALL"]`, `cpus: "2.0"`, `mem_limit: 3g`, `pids_limit: 256`.
- **Production (`deploy/docker-compose.prod.yml`):** Adds `ENVIRONMENT=production`, mandatory `CORS_ORIGINS`, `HF_HUB_OFFLINE=1`, and `caddy` (`caddy:2.8-alpine`, `cap_drop: ["ALL"]`, `cap_add: ["NET_BIND_SERVICE"]`, `no-new-privileges:true`, `0.5` CPU, `256m` RAM, `64` PIDs, persistent `caddy_data` & `caddy_config`). Caddy proxies via Compose DNS `backend:8000` and blocks external `/api/health/diagnostics` (`403`).

## 3. Persistent Volumes & Mounts
- **Named Volumes:** `mlops-mentalhealth_sahhay_app_db`, `mlops-mentalhealth_mlflow_data`, `mlops-mentalhealth_mlflow_artifacts`, `mlops-mentalhealth_hf_cache` (plus `caddy_data`, `caddy_config` in production).
- **Read-Only Binds:** `./backend/models/muril_calibrated_v2:/app/models/muril_calibrated_v2:ro`, `./backend/mlruns:/app/backend/mlruns:ro`, and `./deploy/Caddyfile:/etc/caddy/Caddyfile:ro`.
