# Sahhay Versioning & Lineage Guide

## 1. Git Branching & Commit Workflow
Sahhay uses a three-tier Git branching model inside `D:\mlops-mentalhealth` (`origin`: `https://github.com/ymarcus199/mlops-mentalhealth.git`):
- `main`: Stable, verified baseline and release milestones.
- `develop`: Integration branch for completed phase features.
- `feature/*`: Short-lived branches for isolated improvements (e.g., `feature/phase4-versioning`).

### Standard Windows Workflow
```powershell
cd D:\mlops-mentalhealth
git checkout develop
git checkout -b feature/<topic>
# Make changes, then inspect before staging:
git status -s
git add <specific-files>
git commit -m "feat(<scope>): <concise description>"
```
Do **not** rewrite published history (`git push --force` / `git reset --hard`) and do **not** push without explicit review.

## 2. Dataset & Model Lineage
Lineage is recorded in [lineage.json](file:///d:/mlops-mentalhealth/mlops/registry/lineage.json), linking:
- **Git Baseline Commit:** `8ddf961`
- **Dataset Manifest:** [dataset_manifest.json](file:///d:/mlops-mentalhealth/backend/data/dataset_manifest.json)
- **Training Configuration:** [train_muril.json](file:///d:/mlops-mentalhealth/backend/configs/train_muril.json) (`sha256: b54ecf5b5796192007806755b7afab7932a1016e745737a051ac3d792463c067`)
- **Production Model Registry:** [model_registry.json](file:///d:/mlops-mentalhealth/mlops/registry/model_registry.json) (`v2`, `sha256: d43bf72b2fc360ab41b467964388c92a606acd63d71fd95c6714bac9e16375a0`)
- **MLflow Experiment:** `Sahhay-MuRIL-Experiments` (ID `1`), reproduction runs `aaea9f1104514937b2728cf303fce30e` and `9dfdc209ee3343129c6f2e22c72a0751`.

## 3. Verification Commands (Windows)
Run the automated integrity verifier:
```powershell
cd D:\mlops-mentalhealth
.\backend\.venv\Scripts\python.exe backend\scripts\verify_versioning.py
```
Verify SHA-256 hashes manually in PowerShell:
```powershell
Get-FileHash -Algorithm SHA256 backend\data\sahaay_train.csv, backend\data\sahaay_val.csv, backend\models\muril_calibrated_v2\muril_classifier.joblib
```

## 4. Reproducing a Training Run
```powershell
cd D:\mlops-mentalhealth\backend
$env:PYTHONHASHSEED = "42"
.\.venv\Scripts\python.exe scripts\train_muril_calibrated.py --config configs\train_muril.json --output-dir models\mlflow_repro --run-name sahhay-muril-repro
```

## 5. Retrieving Historical Versions
- **Via Git:**
  ```powershell
  git log --oneline -n 10
  git show <commit-sha>:backend/data/dataset_manifest.json
  git checkout <commit-sha> -- backend/data/sahaay_train.csv backend/data/sahaay_val.csv
  ```
- **Via MLflow:**
  ```powershell
  cd D:\mlops-mentalhealth
  .\backend\.venv\Scripts\python.exe -c "from mlflow.tracking import MlflowClient; c = MlflowClient('sqlite:///D:/mlops-mentalhealth/mlflow.db'); print(c.download_artifacts('aaea9f1104514937b2728cf303fce30e', 'model/muril_classifier.joblib', 'scratch/restored'))"
  ```

## 6. Files That Must Never Be Committed
Enforced by [.gitignore](file:///d:/mlops-mentalhealth/.gitignore):
- `.env`, `.env.*` (except `.env.example`), API keys, and credentials
- Student conversations, journal entries, or personally identifiable information (PII)
- `.venv/`, `backend/.venv/`, `node_modules/`, `frontend/dist/`
- `mlflow.db`, `mlruns/`, `*.db`, `*.sqlite`, `*.sqlite3`
- Temporary run outputs (`backend/models/repro_run*/`, `backend/models/mlflow_run*/`) and `__pycache__/`

## 7. Known Limitations
- DVC is not installed in `backend/.venv` and is deferred until remote object storage is approved (see [DATASET_VERSIONING.md](file:///d:/mlops-mentalhealth/docs/DATASET_VERSIONING.md)).
- The original `muril_calibrated_v2` production artifact was created in Phase 1/2 before Phase 3 MLflow tracking, so its original run has no MLflow run ID (reproduced deterministically in Phase 3 runs).
- Legacy `v1` binary weights in `backend/ml/models/` were excluded by `.gitignore` prior to migration.
