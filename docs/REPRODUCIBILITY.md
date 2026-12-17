# Reproducibility & Environment Management — Sahhay

## 1. Fixed Random Seeds & Determinism Controls
Configured in [train_muril.json](file:///d:/mlops-mentalhealth/backend/configs/train_muril.json) and enforced in [train_muril_calibrated.py](file:///d:/mlops-mentalhealth/backend/scripts/train_muril_calibrated.py):
- `random.seed(42)`, `np.random.seed(42)`, `torch.manual_seed(42)` (`+ torch.cuda.manual_seed_all(42)` if CUDA present)
- `torch.use_deterministic_algorithms(True, warn_only=True)`
  - **Effect of `warn_only=True`:** PyTorch emits a warning rather than raising a `RuntimeError` if an operator on the active backend lacks a deterministic kernel. On CPU here, no deterministic-op errors occurred, though GPU/CUDA runs could silently fall back to a non-deterministic kernel with only a log warning unless `warn_only=False`.
- `StratifiedKFold(n_splits=5, shuffle=True, random_state=42)`
- `LogisticRegression(..., random_state=42)` and `MLPClassifier(..., random_state=42)`

### Important `PYTHONHASHSEED` Note & Corrected Launch Instructions
CPython reads `PYTHONHASHSEED` **at interpreter startup** before executing any Python code; assigning `os.environ["PYTHONHASHSEED"] = "42"` inside `train_muril_calibrated.py` does **not** retroactively fix hash randomization for the already-running process. Always set `PYTHONHASHSEED=42` in the shell **before** launching Python:

```powershell
# PowerShell (Windows)
cd D:\mlops-mentalhealth\backend
$env:PYTHONHASHSEED = "42"
.\.venv\Scripts\python.exe scripts/train_muril_calibrated.py --config configs/train_muril.json
```

```bash
# Bash (Linux/macOS)
cd backend
PYTHONHASHSEED=42 ./.venv/bin/python scripts/train_muril_calibrated.py --config configs/train_muril.json
```

## 2. MuRIL Model & Tokenizer Revision Verification
- **Configured Model & Revision:** `google/muril-base-cased` @ `afd9f36c7923d54e97903922ff1b260d091d202f`
- **Actual Resolved HF Hub Cache Snapshots (Verified in `~/.cache/huggingface/hub/models--google--muril-base-cased/snapshots/`):**
  - **Tokenizer & Config Snapshot (`afd9f36c7923d54e97903922ff1b260d091d202f`):** `config.json`, `tokenizer_config.json`, `vocab.txt`, `special_tokens_map.json`, `pytorch_model.bin`.
  - **Safetensors Weights Snapshot (`f7203dddc4ea4df9606c03fa6e44c6534689f133` via `refs/pr/3`):** `model.safetensors`.
- **Why Logs Showed `commits/main` and `refs/pr/3`:** `afd9f36c7923d54e97903922ff1b260d091d202f` on `main` only hosts `pytorch_model.bin`. In `transformers==5.27.0`, when `model.safetensors` is missing at the pinned commit, `transformers` queries `commits/main` and Hugging Face's auto-converted safetensors PR (`refs/pr/3` $\rightarrow$ `f7203dddc4ea4df9606c03fa6e44c6534689f133`) to load `model.safetensors`. Both training runs resolved the exact same two snapshots.

## 3. Dataset Verification & SHA-256 Checksums
Both training runs used identical `sahaay_train.csv` (4,365 rows) and `sahaay_val.csv` (485 rows). `sahaay_hf_test_clean.csv` (965 rows) is not referenced in `train_muril_calibrated.py` or `configs/train_muril.json` and was never used for training or tuning.

| File | Rows | Size (bytes) | SHA-256 |
|---|---:|---:|---|
| `backend/data/sahaay_train.csv` | 4,365 | 978,272 | `5b1257fffd34aa814b31da6927b8e7a64067371aea19f398a37269cabdce90df` |
| `backend/data/sahaay_val.csv` | 485 | 111,196 | `bdf46594285a43e2a4b4dfc81a6c7cf2ffbde9660888325acf4bbbf377fb3409` |
| `backend/data/sahaay_hf_test_clean.csv` | 965 | 785,415 | `aeb9f6dbd07726cb56d4376bc36ef5543fc2303e0a0aca900ceadec540e88d5c` |

## 4. Pinned Dependency Verification (`D:\mlops-mentalhealth\backend\.venv`)
- **Fresh Install:** `python -m venv .venv` + `pip install -r requirements.txt -r requirements-ml.txt` exited with code `0` (`101` packages installed).
- **Conflict Check (`pip check`):** `No broken requirements found.`
- **Key Versions:** `torch==2.15.0`, `transformers==5.27.0`, `tokenizers==0.23.3`, `scikit-learn==1.10.0`, `numpy==2.5.4`, `pandas==3.1.1`, `joblib==1.6.0`, `huggingface-hub==2.7.0`, `fastapi==0.162.2`, `pydantic==2.14.3`, `pytest==9.2.0`.

## 5. Dual-Run Artifact & Prediction Comparison (`repro_run1` vs. `repro_run2`)
| Check | Run 1 (`repro_run1`) | Run 2 (`repro_run2`) | Comparison / Delta |
|---|---:|---:|---|
| Artifact SHA-256 (`muril_classifier.joblib`) | `20f7519c93d5fe9b0b2add036174634a656d9c02477e81dc1f72d74ee73635e2` | `20f7519c93d5fe9b0b2add036174634a656d9c02477e81dc1f72d74ee73635e2` | **Bit-for-bit identical** (`2,571,590` bytes) |
| `MLPClassifier` `coefs_` & `intercepts_` | — | — | Max `coefs_` delta `0.000000000000`; Max `intercepts_` delta `0.000000000000` |
| Validation Accuracy / Macro F1 / Severe Recall | `0.7876` / `0.7865` / `0.8693` | `0.7876` / `0.7865` / `0.8693` | `0.0000` |
| 15 Sample Predictions & Probabilities | `15 / 15` | `15 / 15` | `15/15` label match; Max prob delta `0.00000000` |
| Single-Message Avg Latency (CPU) | `79.47 ms` | `112.16 ms` | Host CPU scheduling variance |

## 6. Secret Management & Test Verification
- `.env.example` and `backend/.env.example` contain empty placeholders for `JWT_SECRET`, `ENCRYPTION_KEY`, and `GEMINI_API_KEY`; `.gitignore` excludes `.env`, `.env.*`, `.venv/`, `*.db`, and `backend/models/repro_run*/`.
- **Full Backend `pytest -q` (Phase 1 audit):** `131 passed, 2 failed` due to `slowapi`'s production `30/minute` rate limit on `/api/chat/message` (`test_companion_name_sahaay_across_languages` and `test_crisis_path_never_calls_llm` returned HTTP `429` during the continuous burst). Production rate limits were **not** weakened.
- **Targeted Safety & Companion Suite (`pytest tests/test_model_safety.py tests/test_companion.py tests/test_crisis.py -q`):** Verified separately without rate-limit burst collision.

## 7. Remaining Limitations
1. `model.safetensors` is fetched from Hugging Face's auto-converted `refs/pr/3` (`f7203dddc4ea4df9606c03fa6e44c6534689f133`) rather than directly from `afd9f36c7923d54e97903922ff1b260d091d202f` (which only holds `pytorch_model.bin`).
2. Bit-for-bit identity was verified on CPU; CUDA GPUs or different BLAS/OS architectures may still exhibit minor floating-point variance (`warn_only=True`).
3. Upstream Hugging Face datasets in `prepare_dataset.py` do not yet pin dataset commit SHAs (deferred to DVC/versioning phase).
