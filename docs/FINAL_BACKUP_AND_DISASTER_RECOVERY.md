# Final Backup and Disaster Recovery Guide

- **Tooling:** `backend/scripts/encrypted_backup.py` (`AES-256-GCM`, unique 96-bit `os.urandom(12)` nonce, AAD `backup_id|format_version`, SQLite Online Backup API + `PRAGMA integrity_check`), plus `scripts/backup_sahhay.sh` and `scripts/verify_sahhay_backup.sh`.
- **Key Management:** `SAHHAY_BACKUP_KEY_B64` and `SAHHAY_BACKUP_KEY_ID` are stored out-of-band (offline vault), never alongside `.enc` archives or in `manifest.json`. Key rotation (`key-v1` -> `key-v2`) preserves recoverability of older archives.
- **Proposed Schedule & Retention:** Daily DB/MLflow (`14` daily), weekly full (`8` weekly), monthly (`6` monthly). Proposed `RPO <= 24h`, `RTO ~15–30 min` (isolated local DR suite measured at `30.015s`).
- **Offsite Status:** `deploy/backup/offsite.env.example` prepared for S3-compatible / Backblaze B2 with Object Lock; live offsite upload requires provisioning credentials.
