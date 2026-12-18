# Final Operations Runbook

## Daily / Routine Operations
- **Check service health:** `curl -fsS http://127.0.0.1:8000/api/health/ready` (or `https://<domain>/api/health/ready`).
- **Inspect metrics & alerts (via SSH tunnel):** `ssh -L 9090:127.0.0.1:9090 <user>@<vps>` -> `http://127.0.0.1:9090/targets` and `/alerts`.
- **Run encrypted backup:** `SAHHAY_BACKUP_KEY_B64=<key> python3 backend/scripts/encrypted_backup.py backup --output-dir /var/backups/sahhay ...`
- **Verify backup integrity (isolated):** `SAHHAY_BACKUP_KEY_B64=<key> python3 backend/scripts/encrypted_backup.py restore --bundle-dir <bundle> --restore-dir /tmp/dr_check`

## Troubleshooting
- **503 on `/api/health/ready`:** Check `docker logs sahhay-backend` for `muril_calibrated_v2` mount, `hf_cache`, or `DATABASE_URL` permissions (`UID 10001`).
- **High memory / OOM:** `backend` is capped at `3g` (`mem_limit: 3g`); inspect `docker stats sahhay-backend`.
