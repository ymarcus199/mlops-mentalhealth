# Sahhay Dataset Versioning

## 1. DVC Evaluation & Strategy Decision
DVC (`dvc`) was evaluated for `D:\mlops-mentalhealth`:
- **Current Environment:** `dvc` is not installed in `backend/.venv` or globally.
- **Dataset Footprint:** `sahaay_train.csv` (`978,272` bytes) and `sahaay_val.csv` (`111,196` bytes) are both under `1 MB`.
- **Constraint:** No external/cloud DVC remote is approved, and installing `dvc` adds 50+ transitive dependencies to `backend/.venv` without remote storage benefit.
- **Decision:** Use **lightweight Git + SHA-256 manifest versioning** via [dataset_manifest.json](file:///d:/mlops-mentalhealth/backend/data/dataset_manifest.json) and [verify_versioning.py](file:///d:/mlops-mentalhealth/backend/scripts/verify_versioning.py). DVC can be layered on later (`dvc init` + `dvc add`) once a remote store is approved.

## 2. Tracked Datasets & Checksums

| Dataset | Role | Rows | Size (Bytes) | SHA-256 |
| :--- | :--- | ---: | ---: | :--- |
| `backend/data/sahaay_train.csv` | Training | 4,365 | 978,272 | `5b1257fffd34aa814b31da6927b8e7a64067371aea19f398a37269cabdce90df` |
| `backend/data/sahaay_val.csv` | Validation | 485 | 111,196 | `bdf46594285a43e2a4b4dfc81a6c7cf2ffbde9660888325acf4bbbf377fb3409` |
| `backend/data/sahaay_hf_test_clean.csv` | Independent Eval Only | 965 | 785,415 | `aeb9f6dbd07726cb56d4376bc36ef5543fc2303e0a0aca900ceadec540e88d5c` |

> **Policy:** `sahaay_hf_test_clean.csv` is read-only and must never be used for training, cross-validation, or hyperparameter tuning.

## 3. Dataset Verification & Reproduction Commands (Windows)
Verify dataset integrity (rows, byte sizes, and SHA-256 hashes):
```powershell
cd D:\mlops-mentalhealth
.\backend\.venv\Scripts\python.exe backend\scripts\verify_versioning.py
```
Check hashes directly in PowerShell:
```powershell
Get-FileHash -Algorithm SHA256 backend\data\sahaay_train.csv, backend\data\sahaay_val.csv, backend\data\sahaay_hf_test_clean.csv
```
Reproduce dataset generation from source scripts:
```powershell
cd D:\mlops-mentalhealth\backend
.\.venv\Scripts\python.exe scripts\prepare_dataset.py
```
Retrieve a historical dataset version from Git:
```powershell
git checkout <commit-sha> -- backend/data/sahaay_train.csv backend/data/sahaay_val.csv backend/data/dataset_manifest.json
```

## 4. Known Limitations
- Because datasets are stored in Git with SHA-256 manifest verification rather than DVC remote storage, any future dataset expansion above ~50 MB should trigger DVC + remote object storage adoption.
- Private student conversations and journal entries are **never** added to `backend/data/` or tracked in Git/MLflow.
