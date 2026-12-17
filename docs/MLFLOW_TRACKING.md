# MLflow Experiment Tracking — Sahhay (`D:\mlops-mentalhealth`)

## 1. Overview
Sahhay integrates **MLflow (`mlflow==3.18.1`)** into [train_muril_calibrated.py](file:///d:/mlops-mentalhealth/backend/scripts/train_muril_calibrated.py) using a local SQLite tracking backend (`mlflow.db`, with artifacts under `mlruns/`) and a dedicated experiment named **`Sahhay-MuRIL-Experiments`**.

- **Privacy & Safety:** MLflow logs only hyperparameters, dataset SHA-256 checksums, aggregate metrics, dependency versions, and model artifacts. It **never** logs student conversations, journal entries, PII, or API secrets.
- **No Test-Set Leakage:** `backend/data/sahaay_hf_test_clean.csv` is never used for model selection or hyperparameter tuning inside the MLflow training loop.

## 2. Installation
MLflow is pinned in [requirements-ml.txt](file:///d:/mlops-mentalhealth/backend/requirements-ml.txt):
```powershell
cd D:\mlops-mentalhealth\backend
.\.venv\Scripts\pip.exe install -r requirements.txt -r requirements-ml.txt
```

## 3. Configuration
Configured in [train_muril.json](file:///d:/mlops-mentalhealth/backend/configs/train_muril.json) and [.env.example](file:///d:/mlops-mentalhealth/.env.example):
- `mlflow_experiment`: `Sahhay-MuRIL-Experiments` (override via `MLFLOW_EXPERIMENT_NAME` or `--experiment-name`)
- `mlflow_tracking_uri`: `sqlite:///mlflow.db` (resolved to `sqlite:///D:/mlops-mentalhealth/mlflow.db`; override via `MLFLOW_TRACKING_URI` or `--tracking-uri`)

## 4. Running Tracked Training
Always set `PYTHONHASHSEED=42` in the shell before launching Python for full reproducibility:
```powershell
cd D:\mlops-mentalhealth\backend
$env:PYTHONHASHSEED = "42"
.\.venv\Scripts\python.exe scripts/train_muril_calibrated.py --config configs/train_muril.json --output-dir backend/models/mlflow_run1 --run-name sahhay-muril-run-1
```

## 5. Logged Parameters, Metrics, Tags & Artifacts
- **Parameters (`mlflow.log_params`):** `base_model`, `model_revision`, `seed`, `max_length`, `batch_size`, `cv_splits`, `classifier_name`, `mlp_hidden_layer_sizes`, `mlp_early_stopping`, `train_path`, `val_path`, `train_sha256`, `val_sha256`, `train_rows`, `val_rows`.
- **Metrics (`mlflow.log_metrics`):** `val_accuracy`, `val_macro_precision`, `val_macro_recall`, `val_macro_f1`, `val_weighted_f1`, `val_crisis_recall`, `cv_macro_f1_mean`, `cv_macro_f1_std`, `avg_inference_latency_ms`.
- **Tags (`mlflow.set_tags`):** `project=Sahhay`, `phase=Phase-3-MLflow`, `winner_model`, `embedding_dim=768`, plus `dep_<package>` versions (`torch`, `transformers`, `tokenizers`, `scikit-learn`, `numpy`, `pandas`, `joblib`, `huggingface-hub`, `mlflow`).
- **Artifacts (`mlflow.log_artifact`):** `model/muril_classifier.joblib`, `model/config.json`, `reports/eval_report.json`.

## 6. Launching the MLflow UI
From `D:\mlops-mentalhealth`:
```powershell
.\backend\.venv\Scripts\mlflow.exe ui --backend-store-uri sqlite:///D:/mlops-mentalhealth/mlflow.db --host 127.0.0.1 --port 5000
```
Then open `http://127.0.0.1:5000` in your browser and select the **`Sahhay-MuRIL-Experiments`** experiment to compare runs, inspect parameters/metrics, and download logged artifacts.

## 7. Final Phase 3 Verification Audit
- **MlflowClient Run Retrieval:** Verified `Sahhay-MuRIL-Experiments` (experiment ID `1`, `active`) contains 2 `FINISHED` runs:
  - `sahhay-muril-run-1` (`aaea9f1104514937b2728cf303fce30e`)
  - `sahhay-muril-run-2` (`9dfdc209ee3343129c6f2e22c72a0751`)
- **Parameters, Metrics & Tags:** Both runs record all 15 expected parameters, all 9 validation/CV/latency metrics, and all 17 tags (including dependency versions `dep_*` and project/phase metadata).
- **Artifact Integrity & Loading:** Downloaded `model/muril_classifier.joblib`, `model/config.json`, and `reports/eval_report.json` from both runs via `MlflowClient.download_artifacts()`:
  - Both `muril_classifier.joblib` artifacts loaded cleanly via `joblib.load()` (wrapping `MLPClassifier` with `classes_ = [0, 1, 2]`, `predict_proba` output shape `(1, 3)`).
  - Downloaded `muril_classifier.joblib` SHA-256 (`b0cd7caf7f6af9dbed63026b66da6e978bf2214e7594e65f2f339eec22daf78a`) matched the corresponding local training artifacts in `backend/models/mlflow_run1/` and `backend/models/mlflow_run2/` (`Hash match: True`).
  - `model/config.json` and `reports/eval_report.json` parsed cleanly with all expected keys.
- **MLflow UI Restart & Persistence:** Restarted `mlflow ui` against `sqlite:///D:/mlops-mentalhealth/mlflow.db` on `http://127.0.0.1:5000`; `GET /` returned `HTTP 200` and `POST /api/2.0/mlflow/runs/search` returned both `FINISHED` runs. SQLite store (`D:\mlops-mentalhealth\mlflow.db`, `1,032,192` bytes) and artifact directory (`D:\mlops-mentalhealth\backend\mlruns\1\...`) are persistent.
- **Privacy & Untouched Production Assets:** Verified no student conversations, journal entries, PII, or API secrets appear in logged params, metrics, or tags. Production model SHA-256 remains unchanged (`d43bf72b2fc360ab41b467964388c92a606acd63d71fd95c6714bac9e16375a0`) and `backend/data/sahaay_hf_test_clean.csv` remains unchanged (`aeb9f6dbd07726cb56d4376bc36ef5543fc2303e0a0aca900ceadec540e88d5c`).
- **Tests:** `pytest tests/test_model_safety.py tests/test_companion.py tests/test_crisis.py tests/test_distress_deep.py -q` passed (`44 passed in 90.28s`).

## 8. Outstanding Issues
- **Full-Suite SlowAPI Rate-Limit Failures (Retained from Phase 2):** Running the entire backend test suite without per-test limiter isolation can trigger `429 Too Many Requests` on two SlowAPI rate-limited tests. Production rate limits remain intentionally preserved and unmodified.
- **No Dedicated `test_mlflow.py` Unit Test File:** MLflow integration was verified directly via two end-to-end training runs, `MlflowClient` artifact/hash verification, and live MLflow UI REST API checks rather than a standalone `pytest` MLflow test module.
