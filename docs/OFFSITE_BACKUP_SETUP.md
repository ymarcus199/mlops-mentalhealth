# Offsite Encrypted Backup Setup Guide

Template reference: `deploy/backup/offsite.env.example` (placeholders only; no real credentials).

## 1. Encryption Key Separation & Recovery
- Generate a 256-bit key on the secure host: `python backend/scripts/encrypted_backup.py keygen`.
- Store `SAHHAY_BACKUP_KEY_B64` and `SAHHAY_BACKUP_KEY_ID` in an offline vault / password manager **separate** from the VPS and offsite bucket. Never store keys alongside `.enc` archives or in Git.

## 2. Bucket & Access Configuration (S3-Compatible / Backblaze B2)
- Create a dedicated private bucket with **Bucket Versioning** and **Object Lock** (WORM retention) enabled.
- Create a scoped IAM/application key with write + read permissions restricted to that bucket only (deny bucket deletion where possible).

## 3. Upload Verification, Retention & Restore
- Create encrypted bundle via `backend/scripts/encrypted_backup.py backup` (produces `backup.tar.gz.enc` + `manifest.json` with `encrypted_archive_sha256` and per-file SHA-256s).
- Upload both files to offsite storage and verify remote checksum/ETag matches `manifest.json` before marking `offsite_sync_status=1` in `SAHHAY_BACKUP_STATUS_FILE`.
- Proposed non-destructive retention defaults: `14` daily, `8` weekly, `6` monthly (never auto-delete protected historical backups).
- Monitor synchronization via `SahhayOffsiteSyncFailure` and `SahhayBackupFailure` in `deploy/monitoring/alerts.yml`.
- Restore drill: download bundle to `/tmp/dr_restore`, run `encrypted_backup.py restore --bundle-dir ... --restore-dir ...`, verify `PRAGMA integrity_check == ok` and model SHA-256.
