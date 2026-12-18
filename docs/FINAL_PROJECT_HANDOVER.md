# Final Project Handover

## Ownership & Access Transfer
- **Repository:** `https://github.com/ymarcus199/mlops-mentalhealth` (`develop` branch).
- **Operational Docs:**
  - `docs/PRODUCTION_DEPLOYMENT_RUNBOOK.md`
  - `docs/PRODUCTION_LAUNCH_CHECKLIST.md`
  - `docs/GITHUB_PRODUCTION_ENVIRONMENT_SETUP.md`
  - `docs/VPS_INFRASTRUCTURE_SETUP.md`
  - `docs/OFFSITE_BACKUP_SETUP.md`
  - `docs/FINAL_OPERATIONS_RUNBOOK.md` & `docs/FINAL_ROLLBACK_RUNBOOK.md`
- **Preserved Host Backups (keep out of Git):** `mlflow.db.bak.20261217170430`, `mlflow.db.pre_phase7845.bak.20261217170417`, and `D:\SahhayBackups`.

## Immediate Next Actions for Project Owner
1. Configure `production` Environment with required reviewers in GitHub **Settings -> Environments**.
2. Trigger `release-validate.yml`, then `publish-ghcr.yml` (`confirm_publish=PUBLISH`) to publish the immutable `@sha256:` image.
3. Provision Ubuntu 24.04 LTS VPS + DNS + `deploy/.env.production` + offsite S3/B2 bucket, then follow `docs/PRODUCTION_DEPLOYMENT_RUNBOOK.md`.
