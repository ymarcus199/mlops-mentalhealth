# Sahhay Model Versioning

## 1. Model Registry Structure
Model versions and metadata are tracked in [model_registry.json](file:///d:/mlops-mentalhealth/mlops/registry/model_registry.json) alongside [model_metadata.json](file:///d:/mlops-mentalhealth/backend/models/muril_calibrated_v2/model_metadata.json) and [lineage.json](file:///d:/mlops-mentalhealth/mlops/registry/lineage.json).

### Active Production Model (`v2`)
- **Model Name:** `MuRIL-MLPClassifier`
- **Artifact Path:** `backend/models/muril_calibrated_v2/muril_classifier.joblib`
- **Size:** `2,571,338` bytes
- **SHA-256:** `d43bf72b2fc360ab41b467964388c92a606acd63d71fd95c6714bac9e16375a0`
- **Base Encoder:** `google/muril-base-cased` (revision `afd9f36c7923d54e97903922ff1b260d091d202f`)
- **Classifier:** `MLPClassifier(hidden_layer_sizes=(256, 64), activation='relu', early_stopping=True, random_state=42)`
- **Training Config:** [train_muril.json](file:///d:/mlops-mentalhealth/backend/configs/train_muril.json) (`sha256: b54ecf5b5796192007806755b7afab7932a1016e745737a051ac3d792463c067`)
- **Created At:** `2026-12-17T05:09:12.730554+00:00`

### Previous Versions
- **`v1_legacy` (`backend/ml/models/`):** Metadata/evaluation artifacts (`metrics.json`, `comparison_table.md`, `comparison.png`, `deep_vocab.json`) are preserved, while legacy binary weights were excluded by `.gitignore` prior to migration (`artifact_sha256` and `mlflow_run_id` recorded as `unknown`).

## 2. MLflow Run-to-Model Relationship
- **Experiment:** `Sahhay-MuRIL-Experiments` (ID `1`, store `sqlite:///D:/mlops-mentalhealth/mlflow.db`)
- **Original Production Run:** `null` — `muril_calibrated_v2` was trained in Phase 1/2 before Phase 3 MLflow tracking was added.
- **Verified Phase 3 Reproduction Runs:**
  - `sahhay-muril-run-1` (`aaea9f1104514937b2728cf303fce30e`) — `val_macro_f1=0.7865`, `val_crisis_recall=0.8693`, logged `muril_classifier.joblib` SHA-256 `b0cd7caf7f6af9dbed63026b66da6e978bf2214e7594e65f2f339eec22daf78a`
  - `sahhay-muril-run-2` (`9dfdc209ee3343129c6f2e22c72a0751`) — `val_macro_f1=0.7865`, `val_crisis_recall=0.8693`, logged `muril_classifier.joblib` SHA-256 `b0cd7caf7f6af9dbed63026b66da6e978bf2214e7594e65f2f339eec22daf78a`

## 3. Verification & Retrieval Commands (Windows)
Verify production model SHA-256:
```powershell
cd D:\mlops-mentalhealth
Get-FileHash -Algorithm SHA256 backend\models\muril_calibrated_v2\muril_classifier.joblib
.\backend\.venv\Scripts\python.exe backend\scripts\verify_versioning.py
```
Download an MLflow-tracked model artifact:
```powershell
cd D:\mlops-mentalhealth
.\backend\.venv\Scripts\python.exe -c "from mlflow.tracking import MlflowClient; c = MlflowClient('sqlite:///D:/mlops-mentalhealth/mlflow.db'); print(c.download_artifacts('9dfdc209ee3343129c6f2e22c72a0751', 'model/muril_classifier.joblib', 'scratch/mlflow_dl'))"
```
Retrieve a historical model version from Git:
```powershell
git checkout <commit-sha> -- backend/models/muril_calibrated_v2/muril_classifier.joblib mlops/registry/model_registry.json
```

## 4. Known Limitations
- MLflow Model Registry server features (stage transitions) are not deployed separately because the local SQLite tracking backend + JSON registry manifest (`model_registry.json`) provides full traceability without extra server infrastructure.
- Production `muril_classifier.joblib` must not be overwritten without an explicit promotion decision and updated registry entry.
