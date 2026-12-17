"""Train and evaluate distress classifiers on multilingual student messages.

Compares RandomForest, SVM, and LogisticRegression with stratified CV.
Model selection priority: Recall on the 'severe' distress class.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.svm import SVC

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "seed_distress.csv"
OUTPUT_DIR = BASE_DIR / "models"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
METRICS_PATH = OUTPUT_DIR / "metrics.json"
MODEL_PATH = OUTPUT_DIR / "distress_model.joblib"


def load_dataset() -> pd.DataFrame:
    """Load seed distress dataset and validate required columns."""
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found at {DATA_PATH}")

    df = pd.read_csv(DATA_PATH)
    logger.info(
        "Loaded dataset with %d rows across languages: %s",
        len(df),
        df["language"].unique().tolist(),
    )
    logger.info("Class distribution:\n%s", df["distress_level"].value_counts())
    return df


def build_pipeline(classifier: Any) -> Pipeline:
    """Create a text classification pipeline using word and sub-word n-gram TF-IDF."""
    vectorizer = TfidfVectorizer(
        ngram_range=(1, 3),
        analyzer="word",
        max_features=10000,
        sublinear_tf=True,
    )
    return Pipeline(
        [
            ("tfidf", vectorizer),
            ("clf", classifier),
        ]
    )


def evaluate_model(
    name: str,
    pipeline: Pipeline,
    x_train: list[str],
    y_train: list[str],
    x_test: list[str],
    y_test: list[str],
    labels: list[str],
) -> dict[str, Any]:
    """Train on train split, evaluate on test split, and run 5-fold cross-validation."""
    logger.info("Training and evaluating model: %s", name)

    # 1. 5-Fold Stratified Cross Validation on Train Set
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_preds = cross_val_predict(pipeline, x_train, y_train, cv=cv)
    cv_report = classification_report(y_train, cv_preds, output_dict=True, zero_division=0)

    # 2. Fit on full Train and Evaluate on Test Set
    pipeline.fit(x_train, y_train)
    test_preds = pipeline.predict(x_test)
    test_report = classification_report(y_test, test_preds, output_dict=True, zero_division=0)
    cm = confusion_matrix(y_test, test_preds, labels=labels).tolist()

    severe_recall = float(test_report.get("severe", {}).get("recall", 0.0))
    severe_f1 = float(test_report.get("severe", {}).get("f1-score", 0.0))
    macro_f1 = float(test_report.get("macro avg", {}).get("f1-score", 0.0))
    accuracy = float(test_report.get("accuracy", 0.0))

    logger.info(
        "[%s] Accuracy: %.3f, Macro F1: %.3f, Severe Recall: %.3f, Severe F1: %.3f",
        name,
        accuracy,
        macro_f1,
        severe_recall,
        severe_f1,
    )

    return {
        "model_name": name,
        "accuracy": accuracy,
        "macro_f1": macro_f1,
        "severe_recall": severe_recall,
        "severe_f1": severe_f1,
        "cv_severe_recall": float(cv_report.get("severe", {}).get("recall", 0.0)),
        "cv_macro_f1": float(cv_report.get("macro avg", {}).get("f1-score", 0.0)),
        "per_class_metrics": {
            lbl: {
                "precision": float(test_report[lbl]["precision"]),
                "recall": float(test_report[lbl]["recall"]),
                "f1-score": float(test_report[lbl]["f1-score"]),
                "support": int(test_report[lbl]["support"]),
            }
            for lbl in labels
            if lbl in test_report
        },
        "confusion_matrix": {
            "labels": labels,
            "matrix": cm,
        },
    }


def main() -> None:
    """Run model comparison and save best candidate."""
    df = load_dataset()
    labels = ["low", "moderate", "severe"]

    x = df["text"].tolist()
    y = df["distress_level"].tolist()

    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.2, random_state=42, stratify=y
    )

    models_to_compare = [
        (
            "LogisticRegression",
            LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42),
        ),
        (
            "SVM (LinearSVC/RBF)",
            SVC(probability=True, class_weight="balanced", kernel="linear", random_state=42),
        ),
        (
            "RandomForest",
            RandomForestClassifier(n_estimators=100, class_weight="balanced", random_state=42),
        ),
    ]

    all_results = []
    fitted_pipelines = {}

    for name, clf in models_to_compare:
        pipeline = build_pipeline(clf)
        result = evaluate_model(name, pipeline, x_train, y_train, x_test, y_test, labels)
        all_results.append(result)
        fitted_pipelines[name] = pipeline

    # Model Selection Priority: Highest severe-class recall, tie-break on macro_f1
    best_candidate = max(
        all_results,
        key=lambda r: (r["severe_recall"], r["macro_f1"]),
    )
    best_name = best_candidate["model_name"]
    best_pipeline = fitted_pipelines[best_name]

    logger.info("Best model selected by Severe Recall: %s", best_name)

    # Save metrics.json
    metrics_data = {
        "dataset": "ml/data/seed_distress.csv (Synthetic Student Demo Dataset)",
        "selection_priority": "Severe-class Recall",
        "selected_model": best_name,
        "models_evaluated": all_results,
    }
    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(metrics_data, f, indent=2)
    logger.info("Saved comparison metrics to %s", METRICS_PATH)

    # Save best model
    joblib.dump(best_pipeline, MODEL_PATH)
    logger.info("Saved winning model artifact to %s", MODEL_PATH)


if __name__ == "__main__":
    main()
