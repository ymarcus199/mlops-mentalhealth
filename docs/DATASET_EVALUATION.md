# Dataset & Independent Evaluation Report — Sahhay

## 1. Dataset Lineage & Overlap Investigation
All original datasets in `backend/data/` were preserved untouched:

| Dataset File | Rows | Class Distribution | Role & Notes |
|---|---:|---|---|
| `backend/data/sahaay_train.csv` | 4,365 | `low: 1,494`, `moderate: 1,494`, `severe: 1,377` | Training + 5-fold CV (`en`, `hi`, `kn`, `hinglish`, `kanglish`) |
| `backend/data/sahaay_val.csv` | 485 | `low: 166`, `moderate: 166`, `severe: 153` | Stratified 10% validation split (**0** overlap with train) |
| `backend/data/sahaay_hf_test.csv` | 992 | `low: 248`, `moderate: 496`, `severe: 248` | Raw HF `test` split (100% `en`); **not** deduplicated against train/val |
| `backend/data/sahaay_hf_test_clean.csv` | **965** | `low: 233`, `moderate: 496`, `severe: 236` | **New Phase 1 leakage-free test set** (`0` overlap with train/val) |

### Overlap Findings (`sahaay_hf_test.csv`)
- Overlapping rows with `sahaay_train.csv`: **21** (`0` label mismatches)
- Overlapping rows with `sahaay_val.csv`: **6** (`0` label mismatches)
- Internal duplicates in `sahaay_hf_test.csv`: **0**
- Total overlapping rows removed by [evaluate_independent.py](file:///d:/mlops-mentalhealth/backend/scripts/evaluate_independent.py): **27** (`992 - 27 = 965` clean rows).

## 2. Independent Evaluation Results (`sahaay_hf_test_clean.csv`, 965 rows)
Evaluated using `backend/models/muril_calibrated_v2/muril_classifier.joblib` (`MLPClassifier` `argmax`, standalone without rule-based fast-paths):

| Metric | Validation (`sahaay_val.csv`, 485 rows) | Independent Test (`sahaay_hf_test_clean.csv`, 965 rows) | Delta |
|---|---:|---:|---:|
| **Accuracy** | `0.7876` | **`0.7440`** | `-0.0436` |
| **Macro Precision** | `0.7926` | **`0.7251`** | `-0.0675` |
| **Macro Recall** | `0.7898` | **`0.7019`** | `-0.0879` |
| **Macro F1-Score** | `0.7865` | **`0.7102`** | `-0.0763` |
| **Weighted F1-Score** | `0.7866` | **`0.7399`** | `-0.0467` |
| **Severe-Class Recall** | `0.8693` | **`0.6695`** | `-0.1998` |

### Per-Class Metrics (`sahaay_hf_test_clean.csv`)
| Class | Precision | Recall | F1-Score | Support |
|---|---:|---:|---:|---:|
| `low` (0) | `0.7258` | `0.5794` | `0.6444` | 233 |
| `moderate` (1) | `0.7856` | `0.8569` | `0.8197` | 496 |
| `severe` (2) | `0.6639` | `0.6695` | `0.6667` | 236 |

### 3×3 Confusion Matrix (`rows = actual`, `cols = predicted`, `[low, moderate, severe]`)
```text
Raw Counts:                   Row-Normalized (%):
             low   mod   sev               low      mod      sev
low          135    52    46   low      57.94%   22.32%   19.74%
moderate      37   425    34   moderate  7.46%   85.69%    6.85%
severe        14    64   158   severe    5.93%   27.12%   66.95%
```

### Latency (`evaluate_independent.py` on CPU)
- Batch embedding extraction (965 rows, `batch_size=64`): **`364.57 s`**
- Single-message inference latency (20-sample benchmark): **`604.15 ms`** avg | **`769.51 ms`** P95

## 3. Interpretation & Remaining Problems
1. **Why `severe` recall dropped (`0.8693` $\rightarrow$ `0.6695`):** `sahaay_hf_test_clean.csv` is 100% English forum/social-media text (`ourafla`) where 64 of 236 `severe` posts were predicted as `moderate` (`27.12%`) by standalone `MLPClassifier` `argmax`. In live production inference, `crisis.py` Layer 1 lexicon and `distress.py`'s `_CRISIS_PROB_THRESHOLD = 0.50` mitigate this, though standalone model calibration on long English `severe` vs. `moderate` posts remains a clear area for future improvement.
2. **English-only independent split:** `sahaay_hf_test_clean.csv` contains only English (`en: 965`). An independent held-out native `hi`/`kn`/`hinglish`/`kanglish` benchmark CSV is not yet part of `backend/data/`.
3. **Missing legacy emotion model:** `backend/ml/models/emotion_model.joblib` is not tracked in Git (`emotion.py` runs in rule-based mode).
