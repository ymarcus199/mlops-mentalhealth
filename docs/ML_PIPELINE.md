# Machine Learning Pipeline — Sahhay (`D:\mlops-mentalhealth`)

## 1. Architecture & Model Artifact
- **Base Encoder:** `google/muril-base-cased` (frozen transformer, 768-dimensional hidden state)
- **Pooling & Normalization:** Attention-mask-weighted mean pooling over `last_hidden_state`, followed by L2 normalization (`torch.nn.functional.normalize(..., p=2, dim=1)`).
- **Classifier:** `sklearn.neural_network.MLPClassifier(hidden_layer_sizes=(256, 64), activation='relu', early_stopping=True, random_state=42)`
- **Label Mapping:** `0 = low`, `1 = moderate`, `2 = severe`
- **Saved Artifacts (`backend/models/muril_calibrated_v2/`):**
  - `muril_classifier.joblib` (2,571,338 bytes; SHA-256: `d43bf72b2fc360ab41b467964388c92a606acd63d71fd95c6714bac9e16375a0`) — contains the fitted `MLPClassifier` and metadata (`['classifier', 'classifier_name', 'base_model', 'max_length', 'id2label', 'label2id']`). It does **not** bundle `google/muril-base-cased` weights; `distress.py` loads the encoder via `transformers`.
  - `config.json` — model and label mapping config (`max_length = 128`).
  - `eval_report.json` — training-run validation report on `sahaay_val.csv`.
  - `independent_eval_report.json` — Phase 1 evaluation report on `sahaay_hf_test_clean.csv`.
  - `model_metadata.json` — unified artifact lineage, SHA-256 checksum, and validation/test metrics.

## 2. Preprocessing Consistency (Training vs. Live Inference)
| Stage | Training / Eval (`train_muril_calibrated.py`, `evaluate_independent.py`) | Live Inference (`backend/app/services/distress.py`) |
|---|---|---|
| **Text Cleaning** | `prepare_dataset.py` collapses whitespace (`clean_text`) | `companion.py` calls `normalize_text()` before `predict_distress()`. Direct callers of `predict_distress(text)` normalize for rule matching and pass `text` to tokenizer. |
| **Tokenizer** | `AutoTokenizer.from_pretrained("google/muril-base-cased")` | `AutoTokenizer.from_pretrained(self.base_model)` |
| **Tokenization** | `padding=True, truncation=True, max_length=128` | `padding=True, truncation=True, max_length=self.max_length` (`128`) |
| **Embedding** | Mean-pool over `attention_mask` + L2-normalize | Mean-pool over `attention_mask` + L2-normalize |
| **Decision Rule** | `clf.predict(X)` (`argmax`) | `p_severe >= 0.50` (`_CRISIS_PROB_THRESHOLD`) $\rightarrow$ `severe`; else `argmax` (with `has_low` sanity guard) |

## 3. Live Safety & Fallback Architecture
1. **Layer 1 (`crisis.py`):** Deterministic multilingual crisis lexicon (`crisis_lexicon.json`).
2. **Layer 2 (`distress.py`):**
   - Fast-paths for fatigue (`FATIGUE_LOW_INDICATORS` without moderate/severe cues), neutral greetings, and explicit `SEVERE_INDICATORS`.
   - Primary ML predictor: `_MuRILCalibratedPredictor` (`MuRIL-MLPClassifier`) cached once at module level.
   - Automatic fallback chain: `muril_calibrated_v2` $\rightarrow$ legacy `backend/ml/models/distress_model.joblib` (if present) $\rightarrow$ `classify_distress_rule_based()`.
3. **Emotion Classifier (`emotion.py`):** `backend/ml/models/emotion_model.joblib` is absent from Git, so `emotion.py` operates cleanly in `rule-based` fallback mode.
4. **Privacy Guarantee:** No private student conversations or PII are logged during model inference or evaluation.
