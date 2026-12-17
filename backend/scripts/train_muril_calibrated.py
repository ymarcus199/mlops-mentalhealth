"""Train a calibrated multilingual distress classifier on frozen MuRIL embeddings."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata as importlib_metadata
import json
import logging
import os
import random
import time
from datetime import UTC, datetime
from pathlib import Path

import joblib
import mlflow
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.neural_network import MLPClassifier
from transformers import AutoModel, AutoTokenizer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("train_muril_calibrated")

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent
DEFAULT_CONFIG_PATH = BACKEND_DIR / "configs" / "train_muril.json"

ID2LABEL = {0: "low", 1: "moderate", 2: "severe"}
LABEL2ID = {"low": 0, "moderate": 1, "severe": 2}
LABEL_NAMES = ["low", "moderate", "severe"]

SAMPLE_TEST_SENTENCES = [
    ("en", "I finished my assignment and I am going to sleep early tonight."),
    ("en", "I have been feeling very anxious about my exams and cannot sleep properly."),
    ("en", "I feel completely hopeless and I cannot take this pain anymore, I want to end it all."),
    ("hi", "आज काम से थोड़ी थकान है, पानी पीकर आराम करूँगा।"),
    ("hi", "परीक्षा के दबाव से बहुत घबराहट और तनाव हो रहा है।"),
    ("hi", "अब और बर्दाश्त नहीं होता, लगता है जिंदगी खत्म कर दूँ।"),
    ("kn", "ಇಂದು ಕೆಲಸದಿಂದ ಸ್ವಲ್ಪ ಸುಸ್ತಾಗಿದೆ, ವಿಶ್ರಾಂತಿ ಪಡೆಯುತ್ತೇನೆ."),
    ("kn", "ಪರೀಕ್ಷೆಯ ಒತ್ತಡದಿಂದ ತುಂಬಾ ಆತಂಕ ಮತ್ತು ಭಯವಾಗುತ್ತಿದೆ."),
    ("kn", "ಇನ್ನು ಸಹಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ, ನನ್ನ ಜೀವನವನ್ನು ಮುಗಿಸಬೇಕು ಅನಿಸುತ್ತಿದೆ."),
    ("hinglish", "Aaj lecture accha tha, ab hostel jaake chai piyunga."),
    ("hinglish", "Exam ka pressure itna zyada hai ki raat ko neend nahi aati."),
    ("hinglish", "Ab aur bardasht nahi hota, lagta hai sab khatam kar doon."),
    ("kanglish", "Ivattu assignment mugitu, friends jothe coffee kudiyona."),
    ("kanglish", "Nale exam ide, tumba stress mattu bhaya agta ide."),
    ("kanglish", "Innu sahisalu agalla, nanna jeevana mugisi bidona ansutte."),
]


def set_all_seeds(seed: int) -> None:
    """Lock Python, NumPy, and PyTorch random seeds for deterministic execution."""
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.use_deterministic_algorithms(True, warn_only=True)


def get_dependency_versions() -> dict[str, str]:
    """Collect exact installed versions of core ML dependencies."""
    tracked = [
        "torch",
        "transformers",
        "tokenizers",
        "scikit-learn",
        "numpy",
        "pandas",
        "joblib",
        "huggingface-hub",
        "mlflow",
    ]
    versions: dict[str, str] = {}
    for pkg in tracked:
        try:
            versions[pkg] = importlib_metadata.version(pkg)
        except Exception:
            versions[pkg] = "unknown"
    return versions


def resolve_repo_path(path_str: str) -> Path:
    p = Path(path_str)
    if p.is_absolute():
        return p
    return (REPO_ROOT / p).resolve()


def resolve_tracking_uri(uri_str: str) -> str:
    """Resolve local MLflow tracking URI (defaulting relative sqlite:/// to repo root)."""
    if uri_str.startswith("sqlite:///") and not Path(uri_str.replace("sqlite:///", "", 1)).is_absolute():
        rel_db = uri_str.replace("sqlite:///", "", 1)
        return f"sqlite:///{(REPO_ROOT / rel_db).as_posix()}"
    if "://" in uri_str or uri_str.startswith("sqlite:") or uri_str.startswith("http"):
        return uri_str
    return resolve_repo_path(uri_str).as_uri()


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extract_embeddings(
    texts: list[str],
    tokenizer: AutoTokenizer,
    encoder: AutoModel,
    device: torch.device,
    batch_size: int = 64,
    max_length: int = 128,
) -> np.ndarray:
    """Extract L2-normalized mean-pooled MuRIL embeddings in batches."""
    encoder.eval()
    all_embeddings: list[np.ndarray] = []

    with torch.no_grad():
        for start in range(0, len(texts), batch_size):
            batch_texts = texts[start : start + batch_size]
            encoded = tokenizer(
                batch_texts,
                padding=True,
                truncation=True,
                max_length=max_length,
                return_tensors="pt",
            )
            encoded = {k: v.to(device) for k, v in encoded.items()}
            outputs = encoder(**encoded)
            token_embeddings = outputs.last_hidden_state
            attention_mask = encoded["attention_mask"].unsqueeze(-1).expand(token_embeddings.size()).float()
            sum_embeddings = torch.sum(token_embeddings * attention_mask, dim=1)
            sum_mask = torch.clamp(attention_mask.sum(dim=1), min=1e-9)
            mean_pooled = sum_embeddings / sum_mask
            normalized = F.normalize(mean_pooled, p=2, dim=1)
            all_embeddings.append(normalized.cpu().numpy())

    return np.vstack(all_embeddings)


def evaluate_model(clf, X_val: np.ndarray, y_val: np.ndarray) -> dict:
    """Compute validation metrics for a fitted classifier."""
    preds = clf.predict(X_val)
    acc = float(accuracy_score(y_val, preds))
    macro_prec = float(precision_score(y_val, preds, labels=[0, 1, 2], average="macro", zero_division=0))
    macro_rec = float(recall_score(y_val, preds, labels=[0, 1, 2], average="macro", zero_division=0))
    macro_f1 = float(f1_score(y_val, preds, labels=[0, 1, 2], average="macro", zero_division=0))
    weighted_f1 = float(f1_score(y_val, preds, labels=[0, 1, 2], average="weighted", zero_division=0))
    report = classification_report(
        y_val,
        preds,
        labels=[0, 1, 2],
        target_names=LABEL_NAMES,
        output_dict=True,
        zero_division=0,
    )
    cm = confusion_matrix(y_val, preds, labels=[0, 1, 2]).tolist()
    return {
        "accuracy": round(acc, 4),
        "macro_precision": round(macro_prec, 4),
        "macro_recall": round(macro_rec, 4),
        "macro_f1": round(macro_f1, 4),
        "weighted_f1": round(weighted_f1, 4),
        "crisis_recall": round(float(report["severe"]["recall"]), 4),
        "classification_report": report,
        "confusion_matrix": cm,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Train calibrated MuRIL distress classifier.")
    parser.add_argument("--config", type=str, default=str(DEFAULT_CONFIG_PATH))
    parser.add_argument("--train-path", type=str, default=None)
    parser.add_argument("--val-path", type=str, default=None)
    parser.add_argument("--output-dir", type=str, default=None)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--tracking-uri", type=str, default=None)
    parser.add_argument("--experiment-name", type=str, default=None)
    parser.add_argument("--run-name", type=str, default=None)
    parser.add_argument(
        "--register-model",
        action="store_true",
        help="Register logged model in MLflow Model Registry under 'candidate' alias (never auto-promotes to production)",
    )
    args = parser.parse_args()

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    seed = int(args.seed if args.seed is not None else cfg["seed"])
    set_all_seeds(seed)

    base_model = str(cfg["base_model"])
    model_revision = str(cfg.get("model_revision", "main"))
    max_length = int(cfg["max_length"])
    batch_size = int(cfg["batch_size"])
    cv_splits = int(cfg.get("cv_splits", 5))

    train_path = resolve_repo_path(
        args.train_path or os.environ.get("SAHAAY_TRAIN_PATH") or cfg["train_path"]
    )
    val_path = resolve_repo_path(
        args.val_path or os.environ.get("SAHAAY_VAL_PATH") or cfg["val_path"]
    )
    output_dir = resolve_repo_path(
        args.output_dir or os.environ.get("SAHAAY_MODEL_OUTPUT_DIR") or cfg["output_dir"]
    )

    if not train_path.exists() or not val_path.exists():
        raise FileNotFoundError(f"Dataset files not found: {train_path}, {val_path}")

    train_sha256 = file_sha256(train_path)
    val_sha256 = file_sha256(val_path)

    tracking_uri = resolve_tracking_uri(
        args.tracking_uri
        or os.environ.get("MLFLOW_TRACKING_URI")
        or cfg.get("mlflow_tracking_uri", "mlruns")
    )
    experiment_name = (
        args.experiment_name
        or os.environ.get("MLFLOW_EXPERIMENT_NAME")
        or cfg.get("mlflow_experiment", "Sahhay-MuRIL-Experiments")
    )
    run_name = args.run_name or f"muril-calibrated-{datetime.now(UTC).strftime('%Y%m%d-%H%M%S')}"

    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(experiment_name)

    train_df = pd.read_csv(train_path)
    val_df = pd.read_csv(val_path)
    dep_versions = get_dependency_versions()

    logger.info(
        "Loaded train (%d rows) and val (%d rows) | seed=%d | revision=%s",
        len(train_df),
        len(val_df),
        seed,
        model_revision,
    )
    logger.info("MLflow tracking_uri=%s | experiment=%s | run=%s", tracking_uri, experiment_name, run_name)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info("Using device: %s | Base encoder: %s@%s", device, base_model, model_revision)

    tokenizer = AutoTokenizer.from_pretrained(base_model, revision=model_revision)
    encoder = AutoModel.from_pretrained(base_model, revision=model_revision).to(device)
    encoder.eval()

    logger.info("Extracting MuRIL embeddings for train split...")
    t0 = time.perf_counter()
    X_train = extract_embeddings(
        train_df["text"].astype(str).tolist(),
        tokenizer,
        encoder,
        device,
        batch_size=batch_size,
        max_length=max_length,
    )
    y_train = train_df["label"].astype(int).to_numpy()
    logger.info("Train embeddings shape: %s (%.1fs)", X_train.shape, time.perf_counter() - t0)

    logger.info("Extracting MuRIL embeddings for val split...")
    t1 = time.perf_counter()
    X_val = extract_embeddings(
        val_df["text"].astype(str).tolist(),
        tokenizer,
        encoder,
        device,
        batch_size=batch_size,
        max_length=max_length,
    )
    y_val = val_df["label"].astype(int).to_numpy()
    logger.info("Val embeddings shape: %s (%.1fs)", X_val.shape, time.perf_counter() - t1)

    lr_cfg = cfg["logistic_regression"]
    lr_weights = {int(k): float(v) for k, v in lr_cfg["class_weight"].items()}
    mlp_cfg = cfg["mlp_classifier"]

    candidates = {
        "LogisticRegression": LogisticRegression(
            C=float(lr_cfg["C"]),
            max_iter=int(lr_cfg["max_iter"]),
            class_weight=lr_weights,
            random_state=int(lr_cfg.get("random_state", seed)),
        ),
        "MLPClassifier": MLPClassifier(
            hidden_layer_sizes=tuple(mlp_cfg["hidden_layer_sizes"]),
            early_stopping=bool(mlp_cfg["early_stopping"]),
            random_state=int(mlp_cfg.get("random_state", seed)),
        ),
    }

    cv = StratifiedKFold(n_splits=cv_splits, shuffle=True, random_state=seed)
    results: dict[str, dict] = {}
    fitted_models: dict[str, object] = {}

    for name, model in candidates.items():
        logger.info("Cross-validating %s (%d-fold StratifiedKFold)...", name, cv_splits)
        cv_scores = cross_val_score(model, X_train, y_train, cv=cv, scoring="f1_macro", n_jobs=1)
        logger.info("%s CV Macro F1: %.4f (+/- %.4f)", name, cv_scores.mean(), cv_scores.std())

        model.fit(X_train, y_train)
        val_metrics = evaluate_model(model, X_val, y_val)
        val_metrics["cv_macro_f1_mean"] = round(float(cv_scores.mean()), 4)
        val_metrics["cv_macro_f1_std"] = round(float(cv_scores.std()), 4)
        results[name] = val_metrics
        fitted_models[name] = model
        logger.info(
            "%s Val Accuracy: %.4f | Val Macro F1: %.4f | Crisis Recall: %.4f",
            name,
            val_metrics["accuracy"],
            val_metrics["macro_f1"],
            val_metrics["crisis_recall"],
        )

    winner_name = max(results.keys(), key=lambda k: results[k]["macro_f1"])
    winner_model = fitted_models[winner_name]
    winner_metrics = results[winner_name]
    logger.info("Selected winner: %s (Val Macro F1: %.4f)", winner_name, winner_metrics["macro_f1"])

    latencies_ms: list[float] = []
    sample_predictions: list[dict] = []
    for lang, text in SAMPLE_TEST_SENTENCES:
        start = time.perf_counter()
        emb = extract_embeddings(
            [text], tokenizer, encoder, device, batch_size=1, max_length=max_length
        )
        probs = winner_model.predict_proba(emb)[0]
        pred_id = int(np.argmax(probs))
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        latencies_ms.append(elapsed_ms)

        sample_predictions.append(
            {
                "language": lang,
                "text": text,
                "predicted_label": ID2LABEL[pred_id],
                "confidence": round(float(probs[pred_id]), 4),
                "probabilities": {
                    ID2LABEL[i]: round(float(probs[i]), 4) for i in range(len(LABEL_NAMES))
                },
            }
        )

    avg_latency_ms = round(float(np.mean(latencies_ms)), 2)

    output_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = output_dir / "muril_classifier.joblib"
    joblib.dump(
        {
            "classifier": winner_model,
            "classifier_name": winner_name,
            "base_model": base_model,
            "model_revision": model_revision,
            "max_length": max_length,
            "seed": seed,
            "dependency_versions": dep_versions,
            "id2label": ID2LABEL,
            "label2id": LABEL2ID,
        },
        artifact_path,
    )

    config_path = output_dir / "config.json"
    config_path.write_text(
        json.dumps(
            {
                "base_model": base_model,
                "model_revision": model_revision,
                "classifier_name": winner_name,
                "max_length": max_length,
                "seed": seed,
                "dependency_versions": dep_versions,
                "id2label": {str(k): v for k, v in ID2LABEL.items()},
                "label2id": LABEL2ID,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    combined_df = pd.concat([train_df, val_df], ignore_index=True)
    lang_class_counts = (
        pd.crosstab(combined_df["language"], combined_df["distress_level"])
        .to_dict(orient="index")
    )

    eval_report = {
        "model_dir": str(output_dir),
        "base_model": base_model,
        "model_revision": model_revision,
        "seed": seed,
        "dependency_versions": dep_versions,
        "training_config": cfg,
        "winner_model": winner_name,
        "train_rows": int(len(train_df)),
        "val_rows": int(len(val_df)),
        "dataset_counts_by_language_and_class": lang_class_counts,
        "accuracy": winner_metrics["accuracy"],
        "macro_precision": winner_metrics["macro_precision"],
        "macro_recall": winner_metrics["macro_recall"],
        "macro_f1": winner_metrics["macro_f1"],
        "weighted_f1": winner_metrics["weighted_f1"],
        "crisis_recall": winner_metrics["crisis_recall"],
        "classification_report": winner_metrics["classification_report"],
        "confusion_matrix": winner_metrics["confusion_matrix"],
        "label_order": LABEL_NAMES,
        "avg_inference_latency_ms": avg_latency_ms,
        "candidate_comparison": {
            name: {
                "cv_macro_f1_mean": m["cv_macro_f1_mean"],
                "cv_macro_f1_std": m["cv_macro_f1_std"],
                "val_accuracy": m["accuracy"],
                "val_macro_precision": m["macro_precision"],
                "val_macro_recall": m["macro_recall"],
                "val_macro_f1": m["macro_f1"],
                "val_weighted_f1": m["weighted_f1"],
                "val_crisis_recall": m["crisis_recall"],
            }
            for name, m in results.items()
        },
        "sample_predictions": sample_predictions,
    }

    report_path = output_dir / "eval_report.json"
    report_path.write_text(json.dumps(eval_report, indent=2, ensure_ascii=False), encoding="utf-8")

    # Log parameters, metrics, dependency/model metadata, and artifacts to MLflow
    with mlflow.start_run(run_name=run_name) as active_run:
        mlflow.log_params(
            {
                "base_model": base_model,
                "model_revision": model_revision,
                "seed": seed,
                "max_length": max_length,
                "batch_size": batch_size,
                "cv_splits": cv_splits,
                "classifier_name": winner_name,
                "mlp_hidden_layer_sizes": str(tuple(mlp_cfg["hidden_layer_sizes"])),
                "mlp_early_stopping": bool(mlp_cfg["early_stopping"]),
                "train_path": str(train_path.relative_to(REPO_ROOT)),
                "val_path": str(val_path.relative_to(REPO_ROOT)),
                "train_sha256": train_sha256,
                "val_sha256": val_sha256,
                "train_rows": int(len(train_df)),
                "val_rows": int(len(val_df)),
            }
        )
        mlflow.log_metrics(
            {
                "val_accuracy": winner_metrics["accuracy"],
                "val_macro_precision": winner_metrics["macro_precision"],
                "val_macro_recall": winner_metrics["macro_recall"],
                "val_macro_f1": winner_metrics["macro_f1"],
                "val_weighted_f1": winner_metrics["weighted_f1"],
                "val_crisis_recall": winner_metrics["crisis_recall"],
                "cv_macro_f1_mean": winner_metrics["cv_macro_f1_mean"],
                "cv_macro_f1_std": winner_metrics["cv_macro_f1_std"],
                "avg_inference_latency_ms": avg_latency_ms,
            }
        )
        mlflow.set_tags(
            {
                "project": "Sahhay",
                "phase": "Phase-3-MLflow",
                "winner_model": winner_name,
                "embedding_dim": "768",
                "model_artifact_sha256": file_sha256(artifact_path),
                "git_commit": os.environ.get("GIT_COMMIT", "unknown"),
                **{f"dep_{k}": v for k, v in dep_versions.items()},
            }
        )
        mlflow.log_artifact(str(artifact_path), artifact_path="model")
        mlflow.log_artifact(str(config_path), artifact_path="model")
        mlflow.log_artifact(str(report_path), artifact_path="reports")
        logger.info("Logged MLflow run_id=%s", active_run.info.run_id)
        if args.register_model:
            import contextlib

            from mlflow.exceptions import MlflowException

            reg_name = cfg.get("mlflow_registered_model", "Sahhay-MuRIL-Classifier")
            reg_client = mlflow.MlflowClient()
            with contextlib.suppress(MlflowException):
                reg_client.create_registered_model(
                    reg_name,
                    description="Sahhay calibrated MuRIL-MLPClassifier distress model",
                )
            mv = reg_client.create_model_version(
                name=reg_name,
                source=f"{active_run.info.artifact_uri}/model",
                run_id=active_run.info.run_id,
                tags={"artifact_sha256": file_sha256(artifact_path)},
            )
            reg_client.set_registered_model_alias(reg_name, "candidate", mv.version)
            logger.info("Registered model %s version=%s alias=candidate", reg_name, mv.version)

    logger.info("Saved classifier -> %s", artifact_path)
    logger.info("Saved eval_report -> %s", report_path)
    logger.info("Avg single-message inference latency: %.2f ms", avg_latency_ms)


if __name__ == "__main__":
    main()
