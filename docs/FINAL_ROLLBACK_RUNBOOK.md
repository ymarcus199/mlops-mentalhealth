# Final Rollback Runbook

## Application Image & Configuration Rollback
1. **Do NOT rotate `JWT_SECRET` or `ENCRYPTION_KEY`** during rollback (keeps active sessions and Fernet-encrypted database rows readable).
2. **Take a pre-rollback snapshot:** Run `encrypted_backup.py backup` before changing containers.
3. **Revert `SAHHAY_BACKEND_IMAGE`** in `deploy/.env.production` to the previously verified immutable `@sha256:` digest (never `:latest`).
4. **Pull & restart:**
   - `docker pull "$SAHHAY_BACKEND_IMAGE"`
   - `docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml --env-file deploy/.env.production up -d`
5. **Verify:** Confirm `https://<domain>/api/health/ready` returns HTTP `200`, `distress_model.ready: true`, and `mlflow` connectivity is `ok`.
6. **If database rollback is also required:** Restore `mann_saathi.db` / `mlflow.db` into an isolated staging directory via `encrypted_backup.py restore`, verify `PRAGMA integrity_check == ok`, stop `sahhay-backend`, and copy into the named volume.
