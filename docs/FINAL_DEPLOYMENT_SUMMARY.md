# Final Deployment Summary

- **Target Deployment Topology:** Ubuntu 24.04 LTS VPS (`4 vCPU / 8 GB RAM / 80 GB NVMe SSD` recommended) running `docker-compose.yml` + `deploy/docker-compose.prod.yml` (`sahhay-backend` on `127.0.0.1:8000` + `sahhay-caddy` on `80/443`, optional `sahhay-prometheus` on `127.0.0.1:9090`).
- **Fail-Closed Image Policy:** `deploy/docker-compose.prod.yml` enforces `${SAHHAY_BACKEND_IMAGE:?SAHHAY_BACKEND_IMAGE must be set to an immutable @sha256: digest}` — deployment fails closed if no immutable digest is supplied.
- **Persistent Volumes:** `sahhay_app_db`, `mlflow_data`, `mlflow_artifacts`, `hf_cache`, `caddy_data`, `caddy_config`, `prometheus_data`.
- **Current Deployment State:** Not deployed to a live VPS (awaiting VPS provisioning, DNS, `production` Environment setup, and GHCR `@sha256:` image publishing).
