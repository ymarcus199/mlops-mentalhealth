# Final Environment Configuration Reference

All values below match `backend/app/config.py`, `docker-compose.yml`, and `deploy/docker-compose.prod.yml`. Never commit real secrets.

| Variable | Required in Prod | Description / Purpose |
| :--- | :---: | :--- |
| `ENVIRONMENT` | Yes | Must be `production` (enables strict secret validation, HSTS, disables `/docs`) |
| `JWT_SECRET` | Yes | 64-hex random secret (`secrets.token_hex(32)`) for `HS256` JWT signing |
| `ENCRYPTION_KEY` | Yes | Fernet key (`Fernet.generate_key().decode()`) for field-level DB encryption |
| `SAHHAY_BACKEND_IMAGE` | Yes | Immutable GHCR `@sha256:` digest (fail-closed in `docker-compose.prod.yml`) |
| `SAHHAY_DOMAIN` | Yes | Exact domain for Caddy automatic HTTPS (`deploy/Caddyfile`) |
| `CORS_ORIGINS` | Yes | Exact HTTPS origin(s), e.g. `https://<domain>` |
| `DATABASE_URL` | Yes | `sqlite+aiosqlite:////app/data_db/mann_saathi.db` |
| `MLFLOW_TRACKING_URI` | Yes | `sqlite:////app/mlflow_data/mlflow.db` |
| `SAHAAY_MODEL_OUTPUT_DIR` | Yes | `/app/models/muril_calibrated_v2` |
| `HF_HOME` / `HF_HUB_OFFLINE` | Yes | `/app/.cache/huggingface` and `1` (strict offline MuRIL) |
| `SAHHAY_BACKUP_STATUS_FILE` | Optional | Path to JSON status file exposed as non-sensitive gauges on `/metrics` |
| `SAHHAY_BACKUP_KEY_B64` | Backup host | 256-bit AES-GCM key kept in offline vault (never on repo or with `.enc` files) |
