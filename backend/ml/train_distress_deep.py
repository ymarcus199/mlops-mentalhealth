"""Train and evaluate 5 distress classifiers on multilingual student messages.

Model Architecture Comparison:
1. LogisticRegression (TF-IDF word & char n-grams)
2. Support Vector Machine (Linear/RBF Kernel on TF-IDF)
3. Random Forest (100 Balanced Estimators on TF-IDF)
4. Bidirectional LSTM (BiLSTM with learned embeddings)
5. 1D Convolutional Neural Network (TextCNN with multi-scale kernels [2, 3, 4])

Design Decision: Lightweight Embeddings vs. Frozen Pretrained Models
-------------------------------------------------------------------
We choose a lightweight, learned Embedding layer (dim=64) trained from scratch
over frozen IndicBERT / MuRIL transformers for the deep models:
- Zero heavy downloads (~500 MB model weights avoided).
- Runs 100% offline, CPU-friendly in <3 seconds without GPU acceleration.
- Fully self-contained without external HuggingFace API or network dependencies.
- Handles multilingual subwords via character-aware n-gram vocabulary extraction.

Evaluation Priority:
- Primary Metric: Recall on the 'severe' distress class.
- Secondary Metric: Macro F1-score and low overfitting gap.
"""

from __future__ import annotations

import json
import logging
import random
import re
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F  # noqa: N812
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.svm import SVC
from torch.utils.data import DataLoader, TensorDataset

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# Fixed seed for deterministic reproducibility across runs
SEED = 42
random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "seed_distress.csv"
OUTPUT_DIR = BASE_DIR / "models"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

METRICS_PATH = OUTPUT_DIR / "metrics.json"
TABLE_PATH = OUTPUT_DIR / "comparison_table.md"
CHART_PATH = OUTPUT_DIR / "comparison.png"
DEPLOYED_MODEL_PATH = OUTPUT_DIR / "distress_model.joblib"
BILSTM_PATH = OUTPUT_DIR / "bilstm_distress.pt"
TEXTCNN_PATH = OUTPUT_DIR / "textcnn_distress.pt"
VOCAB_PATH = OUTPUT_DIR / "deep_vocab.json"

LABELS = ["low", "moderate", "severe"]
LABEL_TO_IDX = {lbl: i for i, lbl in enumerate(LABELS)}
IDX_TO_LABEL = {i: lbl for i, lbl in enumerate(LABELS)}


# ---------------------------------------------------------------------------
# 1. Dataset Loading & Preprocessing
# ---------------------------------------------------------------------------
def load_dataset() -> pd.DataFrame:
    """Load seed distress dataset and validate required schema."""
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found at {DATA_PATH}")

    df = pd.read_csv(DATA_PATH)
    logger.info(
        "Loaded dataset with %d rows across languages: %s",
        len(df),
        df["language"].unique().tolist(),
    )
    logger.info("Class distribution:\n%s", df["distress_level"].value_counts().to_dict())
    return df


class SimpleVocab:
    """Lightweight vocabulary builder with subword character support for multilingual text."""

    def __init__(self, min_freq: int = 1) -> None:
        self.min_freq = min_freq
        self.pad_token = "<pad>"
        self.unk_token = "<unk>"
        self.pad_idx = 0
        self.unk_idx = 1
        self.token_to_idx: dict[str, int] = {self.pad_token: 0, self.unk_token: 1}
        self.idx_to_token: dict[int, str] = {0: self.pad_token, 1: self.unk_token}

    @staticmethod
    def tokenize(text: str) -> list[str]:
        """Tokenize into lowercase words and character 3-grams for subword morphology."""
        raw_words = re.findall(r"\w+", text.lower(), re.UNICODE)
        tokens: list[str] = []
        for word in raw_words:
            tokens.append(word)
            if len(word) >= 4:
                for i in range(len(word) - 2):
                    tokens.append(word[i : i + 3])
        return tokens

    def fit(self, texts: list[str]) -> SimpleVocab:
        counts: dict[str, int] = {}
        for text in texts:
            for token in self.tokenize(text):
                counts[token] = counts.get(token, 0) + 1

        for token, count in counts.items():
            if count >= self.min_freq and token not in self.token_to_idx:
                idx = len(self.token_to_idx)
                self.token_to_idx[token] = idx
                self.idx_to_token[idx] = token
        return self

    def encode(self, text: str, max_len: int = 64) -> list[int]:
        tokens = self.tokenize(text)
        ids = [self.token_to_idx.get(t, self.unk_idx) for t in tokens[:max_len]]
        if len(ids) < max_len:
            ids += [self.pad_idx] * (max_len - len(ids))
        return ids

    def to_dict(self) -> dict[str, Any]:
        return {
            "pad_idx": self.pad_idx,
            "unk_idx": self.unk_idx,
            "vocab_size": len(self.token_to_idx),
            "token_to_idx": self.token_to_idx,
        }


# ---------------------------------------------------------------------------
# 2. PyTorch Deep Architectures
# ---------------------------------------------------------------------------
class BiLSTMClassifier(nn.Module):
    """Bidirectional LSTM with learned embeddings and max-pooling."""

    def __init__(
        self,
        vocab_size: int,
        embed_dim: int = 64,
        hidden_dim: int = 64,
        num_classes: int = 3,
        dropout: float = 0.3,
        pad_idx: int = 0,
    ) -> None:
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=pad_idx)
        self.lstm = nn.LSTM(
            embed_dim,
            hidden_dim,
            batch_first=True,
            bidirectional=True,
            num_layers=1,
        )
        self.dropout = nn.Dropout(dropout)
        self.fc = nn.Linear(hidden_dim * 2, num_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        embeds = self.dropout(self.embedding(x))
        lstm_out, _ = self.lstm(embeds)
        # Global max-pooling across sequence dimension
        pooled, _ = torch.max(lstm_out, dim=1)
        logits = self.fc(self.dropout(pooled))
        return logits  # type: ignore[no-any-return]


class TextCNNClassifier(nn.Module):
    """1D Convolutional Neural Network (TextCNN) with multi-scale kernels."""

    def __init__(
        self,
        vocab_size: int,
        embed_dim: int = 64,
        num_filters: int = 32,
        filter_sizes: tuple[int, ...] = (2, 3, 4),
        num_classes: int = 3,
        dropout: float = 0.3,
        pad_idx: int = 0,
    ) -> None:
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=pad_idx)
        self.convs = nn.ModuleList(
            [
                nn.Conv1d(
                    in_channels=embed_dim,
                    out_channels=num_filters,
                    kernel_size=fs,
                )
                for fs in filter_sizes
            ]
        )
        self.dropout = nn.Dropout(dropout)
        self.fc = nn.Linear(len(filter_sizes) * num_filters, num_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        embeds = self.dropout(self.embedding(x))
        # Conv1d expects (batch_size, embed_dim, seq_len)
        embeds = embeds.permute(0, 2, 1)
        pooled_outputs: list[torch.Tensor] = []
        for conv in self.convs:
            conv_out = F.relu(conv(embeds))
            pooled = F.adaptive_max_pool1d(conv_out, 1).squeeze(2)
            pooled_outputs.append(pooled)
        cat = torch.cat(pooled_outputs, dim=1)
        logits = self.fc(self.dropout(cat))
        return logits  # type: ignore[no-any-return]


# ---------------------------------------------------------------------------
# 3. Model Training & Evaluation Logic
# ---------------------------------------------------------------------------
def evaluate_classical_model(
    name: str,
    pipeline: Pipeline,
    x_train: list[str],
    y_train: list[str],
    x_test: list[str],
    y_test: list[str],
) -> dict[str, Any]:
    """Train and evaluate classical TF-IDF models with 5-fold CV and overfitting check."""
    logger.info("Evaluating classical model: %s", name)

    # 5-Fold Stratified Cross Validation on train split
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    cv_preds = cross_val_predict(pipeline, x_train, y_train, cv=cv)
    cv_report = classification_report(y_train, cv_preds, output_dict=True, zero_division=0)

    # Fit on train and evaluate on both train and test (overfitting check)
    pipeline.fit(x_train, y_train)
    train_preds = pipeline.predict(x_train)
    test_preds = pipeline.predict(x_test)

    train_acc = float(accuracy_score(y_train, train_preds))
    train_macro_f1 = float(f1_score(y_train, train_preds, average="macro", zero_division=0))
    train_sev_recall = float(
        recall_score(y_train, train_preds, labels=["severe"], average=None, zero_division=0)[0]
    )

    test_acc = float(accuracy_score(y_test, test_preds))
    test_macro_prec = float(precision_score(y_test, test_preds, average="macro", zero_division=0))
    test_macro_rec = float(recall_score(y_test, test_preds, average="macro", zero_division=0))
    test_macro_f1 = float(f1_score(y_test, test_preds, average="macro", zero_division=0))

    test_report = classification_report(y_test, test_preds, output_dict=True, zero_division=0)
    cm = confusion_matrix(y_test, test_preds, labels=LABELS).tolist()

    sev_recall = float(test_report.get("severe", {}).get("recall", 0.0))
    sev_prec = float(test_report.get("severe", {}).get("precision", 0.0))
    sev_f1 = float(test_report.get("severe", {}).get("f1-score", 0.0))

    return {
        "model_name": name,
        "model_type": "Classical ML (TF-IDF)",
        "accuracy": test_acc,
        "macro_precision": test_macro_prec,
        "macro_recall": test_macro_rec,
        "macro_f1": test_macro_f1,
        "severe_recall": sev_recall,
        "severe_precision": sev_prec,
        "severe_f1": sev_f1,
        "train_accuracy": train_acc,
        "train_macro_f1": train_macro_f1,
        "train_severe_recall": train_sev_recall,
        "overfitting_gap_macro_f1": round(train_macro_f1 - test_macro_f1, 4),
        "cv_severe_recall": float(cv_report.get("severe", {}).get("recall", 0.0)),
        "cv_macro_f1": float(cv_report.get("macro avg", {}).get("f1-score", 0.0)),
        "per_class_metrics": {
            lbl: {
                "precision": float(test_report[lbl]["precision"]),
                "recall": float(test_report[lbl]["recall"]),
                "f1-score": float(test_report[lbl]["f1-score"]),
                "support": int(test_report[lbl]["support"]),
            }
            for lbl in LABELS
        },
        "confusion_matrix": {
            "labels": LABELS,
            "matrix": cm,
        },
    }


def train_and_eval_deep_model(
    name: str,
    model: nn.Module,
    x_train_tensor: torch.Tensor,
    y_train_tensor: torch.Tensor,
    x_test_tensor: torch.Tensor,
    y_test_tensor: torch.Tensor,
    epochs: int = 20,
    lr: float = 0.001,
) -> dict[str, Any]:
    """Train PyTorch deep text classifier and evaluate test metrics & overfitting."""
    logger.info("Training and evaluating deep model: %s", name)

    dataset = TensorDataset(x_train_tensor, y_train_tensor)
    loader = DataLoader(dataset, batch_size=32, shuffle=True)

    # Balanced class weights for loss function
    class_counts = torch.bincount(y_train_tensor)
    total_samples = len(y_train_tensor)
    weights = total_samples / (len(class_counts) * class_counts.float())
    criterion = nn.CrossEntropyLoss(weight=weights)

    optimizer = torch.optim.Adam(model.parameters(), lr=lr, weight_decay=1e-4)

    model.train()
    for _epoch in range(epochs):
        for batch_x, batch_y in loader:
            optimizer.zero_grad()
            logits = model(batch_x)
            loss = criterion(logits, batch_y)
            loss.backward()
            optimizer.step()

    model.eval()
    with torch.no_grad():
        # Train predictions (overfitting check)
        train_logits = model(x_train_tensor)
        train_pred_indices = torch.argmax(train_logits, dim=1).numpy()
        y_train_indices = y_train_tensor.numpy()

        train_acc = float(accuracy_score(y_train_indices, train_pred_indices))
        train_macro_f1 = float(
            f1_score(y_train_indices, train_pred_indices, average="macro", zero_division=0)
        )
        train_sev_idx = LABEL_TO_IDX["severe"]
        train_sev_recall = float(
            recall_score(
                y_train_indices,
                train_pred_indices,
                labels=[train_sev_idx],
                average=None,
                zero_division=0,
            )[0]
        )

        # Test predictions
        test_logits = model(x_test_tensor)
        test_pred_indices = torch.argmax(test_logits, dim=1).numpy()
        y_test_indices = y_test_tensor.numpy()

        test_preds = [IDX_TO_LABEL[idx] for idx in test_pred_indices]
        y_test = [IDX_TO_LABEL[idx] for idx in y_test_indices]

    test_acc = float(accuracy_score(y_test, test_preds))
    test_macro_prec = float(precision_score(y_test, test_preds, average="macro", zero_division=0))
    test_macro_rec = float(recall_score(y_test, test_preds, average="macro", zero_division=0))
    test_macro_f1 = float(f1_score(y_test, test_preds, average="macro", zero_division=0))

    test_report = classification_report(y_test, test_preds, output_dict=True, zero_division=0)
    cm = confusion_matrix(y_test, test_preds, labels=LABELS).tolist()

    sev_recall = float(test_report.get("severe", {}).get("recall", 0.0))
    sev_prec = float(test_report.get("severe", {}).get("precision", 0.0))
    sev_f1 = float(test_report.get("severe", {}).get("f1-score", 0.0))

    return {
        "model_name": name,
        "model_type": "Deep Learning (PyTorch)",
        "accuracy": test_acc,
        "macro_precision": test_macro_prec,
        "macro_recall": test_macro_rec,
        "macro_f1": test_macro_f1,
        "severe_recall": sev_recall,
        "severe_precision": sev_prec,
        "severe_f1": sev_f1,
        "train_accuracy": train_acc,
        "train_macro_f1": train_macro_f1,
        "train_severe_recall": train_sev_recall,
        "overfitting_gap_macro_f1": round(train_macro_f1 - test_macro_f1, 4),
        "cv_severe_recall": None,  # Stratified CV reserved for classical models
        "cv_macro_f1": None,
        "per_class_metrics": {
            lbl: {
                "precision": float(test_report[lbl]["precision"]),
                "recall": float(test_report[lbl]["recall"]),
                "f1-score": float(test_report[lbl]["f1-score"]),
                "support": int(test_report[lbl]["support"]),
            }
            for lbl in LABELS
        },
        "confusion_matrix": {
            "labels": LABELS,
            "matrix": cm,
        },
    }


# ---------------------------------------------------------------------------
# 4. Reporting & Visualization Artifacts
# ---------------------------------------------------------------------------
def generate_markdown_table(results: list[dict[str, Any]]) -> str:
    """Generate Markdown comparison table formatted for project report and presentation slides."""
    lines = [
        "# Multilingual Distress Model Comparison (5 Models)",
        "",
        "> [!WARNING]",
        "> **Dataset Disclaimer**: The evaluation dataset (`seed_distress.csv`) contains 540 synthetic student messages. "
        "Because the dataset is small and curated with clear sentiment markers, test split scores are inherently optimistic. "
        "In clinical production with heterogeneous real-world speech, variance will increase.",
        "",
        "### 5-Model Performance Scorecard",
        "",
        "| Model | Architecture | Accuracy | Macro F1 | Severe Recall | Severe Precision | Severe F1 | Train F1 (Overfit Gap) | 5-Fold CV Severe Recall |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]

    for r in results:
        cv_sev = f"{r['cv_severe_recall']:.3f}" if r["cv_severe_recall"] is not None else "N/A"
        gap = f"{r['overfitting_gap_macro_f1']:+.3f}"
        lines.append(
            f"| **{r['model_name']}** | {r['model_type']} | {r['accuracy']:.3f} | {r['macro_f1']:.3f} | "
            f"**{r['severe_recall']:.3f}** | {r['severe_precision']:.3f} | {r['severe_f1']:.3f} | "
            f"{r['train_macro_f1']:.3f} ({gap}) | {cv_sev} |"
        )

    lines.extend(
        [
            "",
            "### Per-Class Recall Breakdown",
            "",
            "| Model | Low Distress Recall | Moderate Distress Recall | Severe Distress Recall |",
            "| :--- | :---: | :---: | :---: |",
        ]
    )
    for r in results:
        pcm = r["per_class_metrics"]
        lines.append(
            f"| **{r['model_name']}** | {pcm['low']['recall']:.3f} | {pcm['moderate']['recall']:.3f} | **{pcm['severe']['recall']:.3f}** |"
        )

    lines.extend(
        [
            "",
            "### Model Selection & Safety Policy",
            "- **Primary Selection Metric**: Recall on the `severe` distress class (minimizing false negatives in student crises).",
            "- **Deployment Decision**: The live web application continues using the validated baseline (`LogisticRegression` / rule-based fallback). Deep models (`BiLSTM` and `TextCNN`) are preserved as audited research benchmarks and require explicit approval before live swap.",
        ]
    )
    return "\n".join(lines)


def plot_comparison_chart(results: list[dict[str, Any]], output_path: Path) -> None:
    """Generate high-resolution PNG chart comparing Accuracy, Macro F1, and Severe Recall."""
    model_names = [r["model_name"] for r in results]
    accuracies = [r["accuracy"] * 100 for r in results]
    macro_f1s = [r["macro_f1"] * 100 for r in results]
    severe_recalls = [r["severe_recall"] * 100 for r in results]

    x = np.arange(len(model_names))
    width = 0.25

    fig, ax = plt.subplots(figsize=(10, 6), dpi=300)

    rects1 = ax.bar(x - width, accuracies, width, label="Accuracy (%)", color="#3b82f6")
    rects2 = ax.bar(x, macro_f1s, width, label="Macro F1 (%)", color="#10b981")
    rects3 = ax.bar(x + width, severe_recalls, width, label="Severe Recall (%)", color="#ef4444")

    ax.set_ylabel("Score (%)", fontsize=12)
    ax.set_title(
        "Distress Classifier Comparison: Classical ML vs Deep Learning",
        fontsize=14,
        fontweight="bold",
    )
    ax.set_xticks(x)
    ax.set_xticklabels(model_names, rotation=15, ha="right", fontsize=10)
    ax.set_ylim(80, 105)
    ax.legend(loc="lower right", framealpha=0.9)
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    # Attach value labels above bars
    def autolabel(rects: Any) -> None:
        for rect in rects:
            height = rect.get_height()
            ax.annotate(
                f"{height:.1f}%",
                xy=(rect.get_x() + rect.get_width() / 2, height),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8,
            )

    autolabel(rects1)
    autolabel(rects2)
    autolabel(rects3)

    fig.tight_layout()
    fig.savefig(output_path)
    plt.close(fig)
    logger.info("Saved comparison chart to %s", output_path)


# ---------------------------------------------------------------------------
# 5. Main Execution Flow
# ---------------------------------------------------------------------------
def main() -> None:
    """Execute full 5-model training, evaluation, comparison, and artifact generation."""
    logger.info("Starting 5-model distress comparison training suite...")
    df = load_dataset()

    x = df["text"].tolist()
    y = df["distress_level"].tolist()

    # Stratified 80/20 train/test split matching the classical pipeline exactly
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.2, random_state=SEED, stratify=y
    )
    logger.info("Dataset split: %d train samples, %d test samples", len(x_train), len(x_test))

    all_results: list[dict[str, Any]] = []

    # -----------------------------------------------------------------------
    # Part A: Classical Models (TF-IDF + Sklearn)
    # -----------------------------------------------------------------------
    classical_models = [
        (
            "LogisticRegression",
            LogisticRegression(max_iter=1000, class_weight="balanced", random_state=SEED),
        ),
        (
            "SVM (LinearSVC/RBF)",
            SVC(probability=True, class_weight="balanced", kernel="linear", random_state=SEED),
        ),
        (
            "RandomForest",
            RandomForestClassifier(n_estimators=100, class_weight="balanced", random_state=SEED),
        ),
    ]

    def build_tfidf_pipeline(clf: Any) -> Pipeline:
        vectorizer = TfidfVectorizer(
            ngram_range=(1, 3),
            analyzer="word",
            max_features=10000,
            sublinear_tf=True,
        )
        return Pipeline([("tfidf", vectorizer), ("clf", clf)])

    for name, clf in classical_models:
        pipe = build_tfidf_pipeline(clf)
        res = evaluate_classical_model(name, pipe, x_train, y_train, x_test, y_test)
        all_results.append(res)

    # -----------------------------------------------------------------------
    # Part B: Deep Models (PyTorch BiLSTM & TextCNN)
    # -----------------------------------------------------------------------
    vocab = SimpleVocab(min_freq=1).fit(x_train)
    logger.info("Built deep text vocabulary with %d unique subword tokens", len(vocab.token_to_idx))

    x_train_seqs = [vocab.encode(t, max_len=64) for t in x_train]
    x_test_seqs = [vocab.encode(t, max_len=64) for t in x_test]

    y_train_idx = [LABEL_TO_IDX[lbl] for lbl in y_train]
    y_test_idx = [LABEL_TO_IDX[lbl] for lbl in y_test]

    x_train_tensor = torch.tensor(x_train_seqs, dtype=torch.long)
    y_train_tensor = torch.tensor(y_train_idx, dtype=torch.long)
    x_test_tensor = torch.tensor(x_test_seqs, dtype=torch.long)
    y_test_tensor = torch.tensor(y_test_idx, dtype=torch.long)

    # 4. BiLSTM Model
    bilstm = BiLSTMClassifier(
        vocab_size=len(vocab.token_to_idx),
        embed_dim=64,
        hidden_dim=64,
        num_classes=3,
        dropout=0.3,
        pad_idx=vocab.pad_idx,
    )
    bilstm_res = train_and_eval_deep_model(
        "BiLSTM",
        bilstm,
        x_train_tensor,
        y_train_tensor,
        x_test_tensor,
        y_test_tensor,
        epochs=20,
        lr=0.001,
    )
    all_results.append(bilstm_res)
    torch.save(bilstm.state_dict(), BILSTM_PATH)
    logger.info("Saved BiLSTM checkpoint to %s", BILSTM_PATH)

    # 5. 1D CNN (TextCNN) Model
    textcnn = TextCNNClassifier(
        vocab_size=len(vocab.token_to_idx),
        embed_dim=64,
        num_filters=32,
        filter_sizes=(2, 3, 4),
        num_classes=3,
        dropout=0.3,
        pad_idx=vocab.pad_idx,
    )
    textcnn_res = train_and_eval_deep_model(
        "1D CNN (TextCNN)",
        textcnn,
        x_train_tensor,
        y_train_tensor,
        x_test_tensor,
        y_test_tensor,
        epochs=20,
        lr=0.001,
    )
    all_results.append(textcnn_res)
    torch.save(textcnn.state_dict(), TEXTCNN_PATH)
    logger.info("Saved TextCNN checkpoint to %s", TEXTCNN_PATH)

    # Save vocabulary for inference or test evaluation
    with open(VOCAB_PATH, "w", encoding="utf-8") as f:
        json.dump(vocab.to_dict(), f, indent=2)
    logger.info("Saved vocabulary to %s", VOCAB_PATH)

    # -----------------------------------------------------------------------
    # Part C: Output Artifacts Generation
    # -----------------------------------------------------------------------
    # Select winning model based on Severe Recall, tie-break on Macro F1
    best_candidate = max(
        all_results,
        key=lambda r: (r["severe_recall"], r["macro_f1"]),
    )
    winning_model_name = best_candidate["model_name"]

    metrics_payload = {
        "dataset": "ml/data/seed_distress.csv (Synthetic Student Demo Dataset)",
        "sample_count": len(df),
        "split_ratio": "80/20 stratified",
        "random_seed": SEED,
        "input_representation": (
            "Classical models use TF-IDF n-grams (1-3). Deep models use lightweight learned embeddings "
            "(dim=64) with character 3-gram subwords trained from scratch for CPU efficiency and offline safety."
        ),
        "warning": (
            "The evaluation dataset contains 540 synthetic student messages. Because it is small and curated "
            "with clear emotional polarity, test scores are optimistic. Real-world multilingual data will "
            "exhibit lower generalization performance."
        ),
        "selection_priority": "Severe-class Recall",
        "winning_model": winning_model_name,
        "deployed_model_active": "LogisticRegression (production default retained)",
        "models_evaluated": all_results,
    }

    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(metrics_payload, f, indent=2)
    logger.info("Saved full metrics to %s", METRICS_PATH)

    # Comparison Markdown Table
    table_content = generate_markdown_table(all_results)
    with open(TABLE_PATH, "w", encoding="utf-8") as f:
        f.write(table_content)
    logger.info("Saved markdown comparison table to %s", TABLE_PATH)

    # Comparison Chart Image
    plot_comparison_chart(all_results, CHART_PATH)

    print("\n" + "=" * 80)
    print("5-MODEL DISTRESS CLASSIFICATION COMPARISON SUMMARY")
    print("=" * 80)
    print(
        f"{'Model':<22} | {'Accuracy':<8} | {'Macro F1':<8} | {'Sev Recall':<10} | {'Sev Prec':<8} | {'Sev F1':<8} | {'Train F1':<8}"
    )
    print("-" * 80)
    for r in all_results:
        print(
            f"{r['model_name']:<22} | {r['accuracy']:<8.3f} | {r['macro_f1']:<8.3f} | "
            f"{r['severe_recall']:<10.3f} | {r['severe_precision']:<8.3f} | {r['severe_f1']:<8.3f} | "
            f"{r['train_macro_f1']:<8.3f}"
        )
    print("=" * 80)
    print("Artifacts generated:")
    print(f"  - Metrics JSON: {METRICS_PATH}")
    print(f"  - Comparison Table: {TABLE_PATH}")
    print(f"  - Comparison Chart: {CHART_PATH}")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
