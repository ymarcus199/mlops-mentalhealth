"""Train and evaluate multi-label emotion classification on student messages."""

from __future__ import annotations

import logging
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import Pipeline

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "models"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_PATH = OUTPUT_DIR / "emotion_model.joblib"


def main() -> None:
    # Minimal synthetic seed data for emotion training
    data = [
        ("I feel so depressed and tearful today", [1, 0, 0, 0, 0, 0, 0, 0]),
        ("My anxiety is out of control before exams", [0, 1, 1, 0, 0, 0, 0, 0]),
        ("Feeling completely exhausted and drained out", [0, 0, 1, 0, 0, 0, 1, 0]),
        ("Nobody talks to me, I feel so isolated and alone", [1, 0, 0, 1, 0, 0, 0, 0]),
        ("I am furious and angry at how unfair this grading was", [0, 0, 0, 0, 1, 0, 0, 0]),
        ("There is no hope left, everything is pointless", [1, 0, 0, 0, 0, 1, 0, 0]),
        (
            "Had a wonderful day with my college friends and feeling peaceful",
            [0, 0, 0, 0, 0, 0, 0, 1],
        ),
    ]
    texts, labels = zip(*data, strict=False)

    pipeline = Pipeline(
        [
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2))),
            ("clf", OneVsRestClassifier(LogisticRegression(max_iter=1000))),
        ]
    )
    pipeline.fit(texts, labels)
    joblib.dump(pipeline, MODEL_PATH)
    logger.info("Trained and saved baseline emotion model to %s", MODEL_PATH)


if __name__ == "__main__":
    main()
