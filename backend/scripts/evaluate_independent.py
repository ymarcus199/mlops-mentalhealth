"""Create a leakage-free HF test set and evaluate muril_calibrated_v2 independently."""

from __future__ import annotations

import hashlib
import json
import logging
import re
import time
from datetime import UTC, datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from transformers import AutoModel, AutoTokenizer

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("evaluate_independent")

BACKEND_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BACKEND_DIR / "data"
MODEL_DIR = BACKEND_DIR / "models" / "muril_calibrated_v2"

LABEL_NAMES = ["low", "moderate", "severe"]
LABEL2ID = {"low": 0, "moderate": 1, "severe": 2}


def norm_text(s: str) -> str:
    return re.sub(r"\s+", " ", str(s).strip().lower())


def extract_embeddings(
    texts: list[str],
    tokenizer: AutoTokenizer,
    encoder: AutoModel,
    device: torch.device,
    batch_size: int = 64,
    max_length: int = 128,
) -> np.ndarray:
    encoder.eval()
    chunks: list[np.ndarray] = []
    with torch.no_grad():
        for start in range(0, len(texts), batch_size):
            batch = texts[start : start + batch_size]
            encoded = tokenizer(
                batch,
                padding=True,
                truncation=True,
                max_length=max_length,
                return_tensors="pt",
            )
            encoded = {k: v.to(device) for k, v in encoded.items()}
            out = encoder(**encoded).last_hidden_state
            mask = encoded["attention_mask"].unsqueeze(-1).expand(out.size()).float()
            pooled = torch.sum(out * mask, dim=1) / torch.clamp(mask.sum(dim=1), min=1e-9)
            normed = F.normalize(pooled, p=2, dim=1)
            chunks.append(normed.cpu().numpy())
    return np.vstack(chunks)


def main() -> None:
    train_df = pd.read_csv(DATA_DIR / "sahaay_train.csv")
    val_df = pd.read_csv(DATA_DIR / "sahaay_val.csv")
    hf_test_df = pd.read_csv(DATA_DIR / "sahaay_hf_test.csv")

    train_norms = set(train_df["text"].map(norm_text))
    val_norms = set(val_df["text"].map(norm_text))
    train_val_norms = train_norms | val_norms

    hf_test_df["_norm"] = hf_test_df["text"].map(norm_text)
    overlap_train_count = int(hf_test_df["_norm"].isin(train_norms).sum())
    overlap_val_count = int(hf_test_df["_norm"].isin(val_norms).sum())
    overlap_union_mask = hf_test_df["_norm"].isin(train_val_norms)
    overlap_union_count = int(overlap_union_mask.sum())

    clean_df = (
        hf_test_df[~overlap_union_mask]
        .drop_duplicates(subset=["_norm"])
        .drop(columns=["_norm"])
        .reset_index(drop=True)
    )

    clean_path = DATA_DIR / "sahaay_hf_test_clean.csv"
    clean_df.to_csv(clean_path, index=False, encoding="utf-8")
    logger.info(
        "Created leakage-free test set -> %s (%d rows; removed %d overlapping rows: %d train, %d val)",
        clean_path,
        len(clean_df),
        overlap_union_count,
        overlap_train_count,
        overlap_val_count,
    )

    # Assert 0 overlap
    clean_norms = set(clean_df["text"].map(norm_text))
    assert len(clean_norms & train_val_norms) == 0, "Leakage remains in clean test set!"

    artifact_path = MODEL_DIR / "muril_classifier.joblib"
    artifact = joblib.load(artifact_path)
    clf = artifact["classifier"]
    base_model = artifact.get("base_model", "google/muril-base-cased")
    max_length = int(artifact.get("max_length", 128))

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tokenizer = AutoTokenizer.from_pretrained(base_model)
    encoder = AutoModel.from_pretrained(base_model).to(device)
    encoder.eval()

    logger.info("Extracting MuRIL embeddings for %d clean test rows...", len(clean_df))
    t0 = time.perf_counter()
    X_test = extract_embeddings(
        clean_df["text"].astype(str).tolist(),
        tokenizer,
        encoder,
        device,
        batch_size=64,
        max_length=max_length,
    )
    batch_embed_sec = time.perf_counter() - t0
    y_true = clean_df["label"].astype(int).to_numpy()
    y_pred = clf.predict(X_test)

    # Measure single-message latency over first 20 samples
    single_latencies_ms: list[float] = []
    for text in clean_df["text"].astype(str).tolist()[:20]:
        s0 = time.perf_counter()
        emb = extract_embeddings([text], tokenizer, encoder, device, batch_size=1, max_length=max_length)
        _ = clf.predict_proba(emb)
        single_latencies_ms.append((time.perf_counter() - s0) * 1000.0)

    acc = float(accuracy_score(y_true, y_pred))
    macro_prec = float(precision_score(y_true, y_pred, labels=[0, 1, 2], average="macro", zero_division=0))
    macro_rec = float(recall_score(y_true, y_pred, labels=[0, 1, 2], average="macro", zero_division=0))
    macro_f1 = float(f1_score(y_true, y_pred, labels=[0, 1, 2], average="macro", zero_division=0))
    weighted_f1 = float(f1_score(y_true, y_pred, labels=[0, 1, 2], average="weighted", zero_division=0))

    cls_report = classification_report(
        y_true,
        y_pred,
        labels=[0, 1, 2],
        target_names=LABEL_NAMES,
        output_dict=True,
        zero_division=0,
    )
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1, 2])
    row_sums = cm.sum(axis=1, keepdims=True)
    cm_pct = np.where(row_sums > 0, (cm / row_sums) * 100.0, 0.0)

    val_report = json.loads((MODEL_DIR / "eval_report.json").read_text(encoding="utf-8"))

    independent_report = {
        "evaluated_at": datetime.now(UTC).isoformat(),
        "model_dir": str(MODEL_DIR),
        "base_model": base_model,
        "classifier_name": artifact.get("classifier_name", type(clf).__name__),
        "dataset": {
            "source_file": str(DATA_DIR / "sahaay_hf_test.csv"),
            "clean_file": str(clean_path),
            "original_rows": int(len(hf_test_df)),
            "removed_overlap_train": overlap_train_count,
            "removed_overlap_val": overlap_val_count,
            "removed_overlap_total": overlap_union_count,
            "clean_rows": int(len(clean_df)),
            "class_distribution": clean_df["distress_level"].value_counts().to_dict(),
            "language_distribution": clean_df["language"].value_counts().to_dict(),
        },
        "metrics": {
            "accuracy": round(acc, 4),
            "macro_precision": round(macro_prec, 4),
            "macro_recall": round(macro_rec, 4),
            "macro_f1": round(macro_f1, 4),
            "weighted_f1": round(weighted_f1, 4),
            "severe_recall": round(float(cls_report["severe"]["recall"]), 4),
            "severe_precision": round(float(cls_report["severe"]["precision"]), 4),
            "severe_f1": round(float(cls_report["severe"]["f1-score"]), 4),
        },
        "classification_report": cls_report,
        "confusion_matrix_counts": cm.tolist(),
        "confusion_matrix_row_pct": [[round(float(x), 2) for x in row] for row in cm_pct],
        "label_order": LABEL_NAMES,
        "latency": {
            "batch_extract_sec": round(batch_embed_sec, 2),
            "single_message_avg_ms": round(float(np.mean(single_latencies_ms)), 2),
            "single_message_p95_ms": round(float(np.percentile(single_latencies_ms, 95)), 2),
        },
        "comparison_vs_validation": {
            "validation_rows": val_report["val_rows"],
            "validation_accuracy": val_report["accuracy"],
            "validation_macro_f1": val_report["macro_f1"],
            "validation_severe_recall": val_report["crisis_recall"],
            "independent_test_rows": int(len(clean_df)),
            "independent_accuracy": round(acc, 4),
            "independent_macro_f1": round(macro_f1, 4),
            "independent_severe_recall": round(float(cls_report["severe"]["recall"]), 4),
            "delta_accuracy": round(acc - float(val_report["accuracy"]), 4),
            "delta_macro_f1": round(macro_f1 - float(val_report["macro_f1"]), 4),
            "delta_severe_recall": round(float(cls_report["severe"]["recall"]) - float(val_report["crisis_recall"]), 4),
        },
    }

    ind_path = MODEL_DIR / "independent_eval_report.json"
    ind_path.write_text(json.dumps(independent_report, indent=2, ensure_ascii=False), encoding="utf-8")

    # Save model_metadata.json
    sha256_hash = hashlib.sha256(artifact_path.read_bytes()).hexdigest()
    metadata = {
        "model_name": "MuRIL-MLPClassifier",
        "version": "v2",
        "artifact_path": "backend/models/muril_calibrated_v2/muril_classifier.joblib",
        "artifact_size_bytes": artifact_path.stat().st_size,
        "artifact_sha256": sha256_hash,
        "base_encoder": base_model,
        "embedding_dim": 768,
        "pooling": "attention_mask_mean_pool + L2_normalize",
        "max_length": max_length,
        "classifier": {
            "type": type(clf).__name__,
            "hidden_layer_sizes": list(clf.hidden_layer_sizes),
            "activation": clf.activation,
            "early_stopping": bool(clf.early_stopping),
            "random_state": clf.random_state,
        },
        "classes": {"0": "low", "1": "moderate", "2": "severe"},
        "datasets": {
            "train_file": "backend/data/sahaay_train.csv",
            "train_rows": int(len(train_df)),
            "val_file": "backend/data/sahaay_val.csv",
            "val_rows": int(len(val_df)),
            "independent_test_file": "backend/data/sahaay_hf_test_clean.csv",
            "independent_test_rows": int(len(clean_df)),
        },
        "validation_metrics": {
            "accuracy": val_report["accuracy"],
            "macro_f1": val_report["macro_f1"],
            "severe_recall": val_report["crisis_recall"],
        },
        "independent_test_metrics": independent_report["metrics"],
        "updated_at": datetime.now(UTC).isoformat(),
    }
    meta_path = MODEL_DIR / "model_metadata.json"
    meta_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")

    logger.info("Saved independent report -> %s", ind_path)
    logger.info("Saved model metadata   -> %s", meta_path)
    print(
        f"INDEPENDENT TEST ({len(clean_df)} rows): "
        f"Acc={acc:.4f} | MacroPrec={macro_prec:.4f} | MacroRec={macro_rec:.4f} | "
        f"MacroF1={macro_f1:.4f} | SevereRecall={cls_report['severe']['recall']:.4f}"
    )


if __name__ == "__main__":
    main()
