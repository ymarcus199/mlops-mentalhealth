# Mann Saathi — Machine Learning & Safety Pipeline

This directory contains the training, evaluation, and dataset artifacts for the distress and emotion classifiers used in Mann Saathi.

---

## 1. Safety Architecture Overview

Safety in Mann Saathi operates under a strict principle of **recall prioritization** and **deterministic guarantees**:
1. **Crisis Detection Runs First**: Before any LLM call, user input passes through a deterministic 3-layer crisis detector.
   - **Layer 1**: Multilingual lexicon matching with negation err-on-flagging across English, Hindi (Devanagari & Hinglish), and Kannada (Script & Kanglish).
   - **Layer 2**: Distress classifier output `severe` above a 0.6 probability threshold.
   - **Layer 3**: LLM safety classification JSON call (skippable if unavailable).
2. **Crisis Response Never Uses LLM**: If crisis is triggered, a pre-written, localized compassionate response is immediately returned along with verified helpline numbers (Tele-MANAS, KIRAN, etc.) and nearby hospital finder triggers.
3. **Graceful Fallback**: If no trained machine learning model exists on disk, the system seamlessly falls back to a rule-based lexical/sentiment scorer. The active mode is clearly exposed on the `/health` diagnostic endpoint.

---

## 2. Dataset Limitations (Honest Disclosure)

- **Synthetic Seed Data**: The file `ml/data/seed_distress.csv` contains **540 synthetic student messages** (60 per class across Low, Moderate, and Severe in English, Hindi, and Kannada).
- **Intended Use**: This synthetic dataset provides a functional baseline for CI/CD, demonstration, and architectural validation without requiring large external downloads.
- **Production Recommendation**:
  - In a real production deployment, this seed dataset should be augmented with real clinical and student-life dialogues.
  - Public English datasets (e.g., Reddit mental health, CLPsych, Dreaddit) should be translated into Indic languages using **AI4Bharat IndicTrans2** and reviewed by native mental health professionals.

---

## 3. Large Model Download Sizes & Options

To train with full transformer embeddings (rather than TF-IDF n-grams):
- **Target Transformer Encoders**:
  - `ai4bharat/IndicBERTv2-MLM-only`: ~500 MB download size.
  - `google/muril-base-cased` (fallback option): ~950 MB download size.
- **Rule on Downloads**: Automated tests and standard development runs do **NOT** download these heavy transformer models. The application runs natively in rule-based or lightweight scikit-learn mode.

---

## 4. Running Training & Evaluation

To train the scikit-learn baseline models (RandomForest, Linear SVM, and LogisticRegression):

```powershell
# From backend directory with venv activated:
python ml/train_distress.py
python ml/evaluate.py
```

The script evaluates all three models with 5-fold stratified cross-validation and selects the best model based on **Recall on the Severe class**, saving the winning pipeline to `ml/models/distress_model.joblib` and metrics to `ml/models/metrics.json`.

