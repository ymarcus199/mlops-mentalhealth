# Project Audit — Sahhay (Migrated from `Mental-Health-App`)

## 1. Repository Overview
- **Source Reference Repository:** `https://github.com/ymarcus199/Mental-Health-App` (336 tracked files inspected)
- **Target Repository:** `https://github.com/ymarcus199/mlops-mentalhealth`
- **Project Name:** **Sahhay** (rebranded from legacy `mann-saathi` / `Sahaay` identifiers where appropriate)

## 2. Frontend Stack (`frontend/`)
- **Framework & Build:** React `18.3.1`, TypeScript, Vite `5.4.x`, Tailwind CSS, React Router DOM `6.22.3`
- **State & Networking:** `@tanstack/react-query`, `axios` (`baseURL: "/api"`), JWT stored in `localStorage`
- **Internationalization:** `i18next` + `react-i18next` with English (`en.json`), Hindi (`hi.json`), and Kannada (`kn.json`)
- **Visualizations & Maps:** `recharts` (mood/screening trends), `leaflet` (hospital map), `lucide-react` icons
- **Pages & Features:**
  - `WelcomePage.tsx` (Consent gate, login/register/anonymous guest mode)
  - `HomePage.tsx`, `ChatPage.tsx` (AI Companion + SOS trigger), `JournalPage.tsx`, `MoodPage.tsx`, `NutritionWellnessPage.tsx`, `ResourcesPage.tsx`, `ScreeningPage.tsx` (PHQ-9 / GAD-7), `SettingsPage.tsx`
  - `SOSModal.tsx` (6 Indian helplines + geolocation/city hospital search)
- **Tests:** Vitest + Testing Library (`frontend/src/test/*.test.ts(x)`) + Playwright (`e2e_full_flow.cjs`)

## 3. Backend Stack (`backend/`)
- **Framework:** FastAPI `>=0.115.0` (`app/main.py`) with `uvicorn[standard]`, `slowapi` rate limiting (`30/minute` chat, `10/minute` auth), hardened CSP/security headers middleware
- **Database & ORM:** SQLAlchemy `>=2.0.0` (async) + `aiosqlite` (`sqlite+aiosqlite:///./mann_saathi.db`) + Alembic migrations (`backend/alembic/`)
- **Models (`backend/app/models/`):** `User`, `ChatSession`, `ChatMessage`, `JournalEntry`, `MoodEntry`, `NutritionLog`, `ScreeningResult`
- **Security:** `passlib[argon2]` + `argon2-cffi`, `python-jose` JWT (`HS256`), `cryptography` Fernet field-level encryption for sensitive chat/journal/nutrition notes
- **API Routers (`backend/app/routers/`):**
  - `/api/auth` (`auth.py`), `/api/chat` (`chat.py`), `/api/me` (`me.py`), `/api/mood` (`mood.py`), `/api/journal` (`journal.py`), `/api/wellness/nutrition` (`nutrition.py`), `/api/screening` (`screening.py`), `/api/resources` (`resources.py`), `/api/helplines` (`helplines.py`), `/api/hospitals` (`hospitals.py`), `/api/geocode` (`geocode.py`), `/health` (`health.py`)

## 4. Machine Learning Workflow & Artifacts
- **Primary Distress Classifier (`backend/models/muril_calibrated_v2/`):**
  - Base Encoder: `google/muril-base-cased` (frozen, `max_length=128`, mean-pooled over `attention_mask`, L2-normalized 768-d embeddings)
  - Classifier: `sklearn.neural_network.MLPClassifier(hidden_layer_sizes=(256, 64), n_layers_=4, activation='relu', early_stopping=True)`
  - Saved Artifact (`muril_classifier.joblib`, 2,571,338 bytes): Stores **only** the `MLPClassifier` + metadata (`['classifier', 'classifier_name', 'base_model', 'max_length', 'id2label', 'label2id']`). It does **not** bundle the `google/muril-base-cased` weights; at inference time, `distress.py` (`_MuRILCalibratedPredictor`) loads `google/muril-base-cased` separately via `transformers`.
  - Classes: `0 = low`, `1 = moderate`, `2 = severe`
  - Saved Eval Metrics (`eval_report.json` on `sahaay_val.csv`, 485 rows): Validation Accuracy `0.7876`, Macro F1 `0.7865`, `crisis_recall` `0.8693` (defined as `severe` class recall `133 / 153 = 0.869281`, `precision = 0.7112`, `f1-score = 0.7824`), Avg CPU Latency `118.32 ms`.
- **Legacy / Fallback ML Assets (`backend/ml/`):**
  - Scripts exist: `train_distress.py`, `train_distress_deep.py` (BiLSTM/TextCNN), `train_emotion.py`, `evaluate.py`
  - **Missing binary artifacts in Git:** `backend/ml/models/distress_model.joblib`, `emotion_model.joblib`, `bilstm_distress.pt`, and `textcnn_distress.pt` are **not** tracked in the reference repository. Verified directly that `app.services.emotion` falls back cleanly to `mode: "rule-based"` (`is_rule_based: True`).
- **Datasets, Usage & Leakage Audit (`backend/data/`, `backend/ml/data/`):**
  - `data/sahaay_train.csv`: **4,365** rows (`low: 1494, moderate: 1494, severe: 1377`) — used for 5-fold CV and final `MLPClassifier` fit.
  - `data/sahaay_val.csv`: **485** rows (`low: 166, moderate: 166, severe: 153`) — used for held-out validation metrics in `eval_report.json`. **0 overlapping texts** with `sahaay_train.csv`.
  - `data/sahaay_hf_test.csv`: **992** rows (`low: 248, moderate: 496, severe: 248`) — generated from HF `test` split, **not** evaluated by `train_muril_calibrated.py`. Contains **21** overlapping texts with `sahaay_train.csv` and **6** with `sahaay_val.csv` (upstream HF overlap).
  - `ml/data/seed_distress.csv`: **540** rows (`low: 180, moderate: 180, severe: 180`) — merged and deduplicated in `prepare_dataset.py`.
- **Prediction & Safety Pipeline (`backend/app/services/`):**
  1. Language detection & normalization (`language.py`)
  2. 3-Layer Crisis Evaluation (`crisis.py`): Layer 1 deterministic multilingual crisis lexicon (`crisis_lexicon.json`) $\rightarrow$ Layer 2 `predict_distress()` (`distress.py`: rule fast-paths + `MuRIL-MLPClassifier` with `_CRISIS_PROB_THRESHOLD = 0.50` + rule-based fallback) $\rightarrow$ Layer 3 optional LLM safety check
  3. Companion Reply (`companion.py` + `llm.py`): `GeminiProvider` (`google-genai`, `GEMINI_API_KEY` not configured in `.env.example` — runtime key status on deployment host is **Unknown** unless provided) with fallback to `fallback_replies.json` and anti-repeat checking (`antirepeat.py`)

## 5. Missing MLOps Components Identified
1. **Containerization & Orchestration:** No `Dockerfile` (backend/frontend) or `docker-compose.yml`.
2. **CI/CD Automation:** No `.github/workflows/` pipelines for automated linting, testing, or container/model validation.
3. **Experiment Tracking & Model Registry:** No MLflow / W&B tracking server or formal stage-promoted model registry (metrics are currently static JSON files like `eval_report.json`).
4. **Data & Model Versioning:** No DVC (`dvc.yaml`) or artifact checksum/lineage tracking for `.csv` datasets and `.joblib` binaries.
5. **Production Observability & Drift Monitoring:** No Prometheus `/metrics` endpoint, Grafana dashboards, or automated data/prediction drift detection on live distress distributions.
6. **Automated Retraining & Continuous Evaluation:** No scheduled or trigger-based retraining pipeline or automated regression gate comparing challenger vs. champion models.
7. **Deployment & Environment Parity:** `backend/ml/models/emotion_model.joblib` is absent from Git, causing `emotion.py` to default to rule-based mode on clean clones.
