# Phase 18 — Repository Finalization & Remote CI Verification Plan

**Final Decision:** **READY FOR COMMIT APPROVAL** *(Pending explicit user authorization to stage, commit, and push)*

## 1. Git Baseline & Hygiene
- **Branch & HEAD:** `develop` @ `5a618ec` (`feat(mlops): finalize Docker hardening, monitoring, CI/CD, and backup/DR readiness (Phases 7.8-8G)`)
- **`git diff --stat`:** `3 files changed, 52 insertions(+), 6 deletions(-)` (`DIFF_CHECK_EXIT=0`)
- **Secret & Naming Audit:** Zero hardcoded secrets, debug breakpoints, or `Mann Saathi`/`Maan Sathi` project naming drift in any modified or new files.

## 2. Explicit Staging Allowlist (24 Individual Files)
### Modified (3)
1. `.github/workflows/ci.yml`
2. `.github/workflows/deploy.yml`
3. `backend/scripts/train_muril_calibrated.py`

### New Files (21)
4. `.github/workflows/publish-ghcr.yml`
5. `backend/tests/test_mlflow_lifecycle.py`
6. `deploy/.env.production.example`
7. `deploy/Caddyfile`
8. `deploy/docker-compose.prod.yml`
9. `docs/CICD_ARCHITECTURE.md`
10. `docs/CICD_OPERATIONS.md`
11. `docs/DOCKER_ARCHITECTURE.md`
12. `docs/DOCKER_OPERATIONS.md`
13. `docs/FINAL_MLOPS_READINESS_ASSESSMENT.md`
14. `docs/MLFLOW_ARCHITECTURE.md`
15. `docs/MLFLOW_OPERATIONS.md`
16. `docs/MLOPS_INTEGRATION_ARCHITECTURE.md`
17. `docs/MLOPS_INTEGRATION_OPERATIONS.md`
18. `docs/PHASE10_RELEASE_VERIFICATION.md`
19. `docs/PHASE11_PRODUCTION_DEPLOYMENT.md`
20. `docs/PHASE12_HOST_READINESS.md`
21. `docs/PHASE13_MLFLOW_AUDIT.md`
22. `docs/PHASE14_DOCKER_AUDIT.md`
23. `docs/PHASE15_CICD_AUDIT.md`
24. `docs/PHASE16_INTEGRATION_AUDIT.md`
25. `docs/PHASE18_REPOSITORY_FINALIZATION.md`

*(Total: 25 individual files — 3 modified + 22 new docs/tests/workflows/deploy templates.)*

## 3. Files Explicitly Excluded from Git
- `.env` (gitignored; live `JWT_SECRET` + `ENCRYPTION_KEY`)
- `mlflow.db`, `mann_saathi.db`, `mlruns/`, `backend/mlruns/` (local tracking/runtime stores)
- `mlflow.db.bak.20261217170430` and `mlflow.db.pre_phase7845.bak.20261217170417` (local untracked backups — **not** ignored by `.gitignore`, must be excluded by never running `git add .`)
- `D:\SahhayBackups` and all 4 Docker named volumes (`hf_cache`, `mlflow_artifacts`, `mlflow_data`, `sahhay_app_db`)

## 4. Proposed Commit Message & Exact Next Commands (Not Executed)
```text
Complete MLOps hardening, MLflow integration, CI/CD and readiness documentation
```
```powershell
git add -- ".github/workflows/ci.yml" ".github/workflows/deploy.yml" ".github/workflows/publish-ghcr.yml" "backend/scripts/train_muril_calibrated.py" "backend/tests/test_mlflow_lifecycle.py" "deploy/.env.production.example" "deploy/Caddyfile" "deploy/docker-compose.prod.yml" "docs/CICD_ARCHITECTURE.md" "docs/CICD_OPERATIONS.md" "docs/DOCKER_ARCHITECTURE.md" "docs/DOCKER_OPERATIONS.md" "docs/FINAL_MLOPS_READINESS_ASSESSMENT.md" "docs/MLFLOW_ARCHITECTURE.md" "docs/MLFLOW_OPERATIONS.md" "docs/MLOPS_INTEGRATION_ARCHITECTURE.md" "docs/MLOPS_INTEGRATION_OPERATIONS.md" "docs/PHASE10_RELEASE_VERIFICATION.md" "docs/PHASE11_PRODUCTION_DEPLOYMENT.md" "docs/PHASE12_HOST_READINESS.md" "docs/PHASE13_MLFLOW_AUDIT.md" "docs/PHASE14_DOCKER_AUDIT.md" "docs/PHASE15_CICD_AUDIT.md" "docs/PHASE16_INTEGRATION_AUDIT.md" "docs/PHASE18_REPOSITORY_FINALIZATION.md"
git diff --cached --stat
git diff --cached --check
git commit -m "Complete MLOps hardening, MLflow integration, CI/CD and readiness documentation"
git push origin develop
```

## 5. Remote CI Verification Plan (Post-Authorization)
- Verify `ci.yml` (`backend-ci` + `docker-build-verify` including prod Compose validation) completes with `success` on the new `origin/develop` commit.
- Note `deploy.yml`, `release-validate.yml`, and `publish-ghcr.yml` remain `NOT RUN` until manually triggered via `workflow_dispatch`.
