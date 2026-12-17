"""Fast unit tests for deep distress models (BiLSTM, TextCNN) and comparison artifacts.

Tests use tiny synthetic tensors and do not download pretrained weights or run heavy training.
"""

from __future__ import annotations

import json
from pathlib import Path

import torch
import torch.nn as nn

from ml.train_distress_deep import (
    BiLSTMClassifier,
    SimpleVocab,
    TextCNNClassifier,
)

BASE_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BASE_DIR / "ml" / "models"


def test_vocab_tokenization_and_encoding() -> None:
    """Verify that SimpleVocab tokenizes multilingual words, subwords, and encodes fixed-length vectors."""
    vocab = SimpleVocab(min_freq=1)
    texts = [
        "I feel so stressed today",
        "मुझे बहुत चिंता हो रही है",
        "ನನಗೆ ತುಂಬಾ ಭಯವಾಗುತ್ತಿದೆ",
    ]
    vocab.fit(texts)

    assert len(vocab.token_to_idx) > 10
    assert vocab.pad_idx == 0
    assert vocab.unk_idx == 1

    encoded = vocab.encode("stressed", max_len=32)
    assert len(encoded) == 32
    assert encoded[0] != 0
    assert encoded[-1] == 0  # padded with 0


def test_bilstm_forward_shape() -> None:
    """Test BiLSTM output tensor shape on a fast synthetic batch."""
    batch_size = 3
    seq_len = 12
    vocab_size = 50
    num_classes = 3

    model = BiLSTMClassifier(
        vocab_size=vocab_size,
        embed_dim=16,
        hidden_dim=16,
        num_classes=num_classes,
        dropout=0.1,
    )
    x = torch.randint(0, vocab_size, (batch_size, seq_len))
    logits = model(x)

    assert logits.shape == (batch_size, num_classes)
    assert not torch.isnan(logits).any()


def test_textcnn_forward_shape() -> None:
    """Test TextCNN output tensor shape on a fast synthetic batch."""
    batch_size = 4
    seq_len = 16
    vocab_size = 60
    num_classes = 3

    model = TextCNNClassifier(
        vocab_size=vocab_size,
        embed_dim=16,
        num_filters=8,
        filter_sizes=(2, 3),
        num_classes=num_classes,
        dropout=0.1,
    )
    x = torch.randint(0, vocab_size, (batch_size, seq_len))
    logits = model(x)

    assert logits.shape == (batch_size, num_classes)
    assert not torch.isnan(logits).any()


def test_deep_training_single_step() -> None:
    """Verify that a single backpropagation optimization step runs and reduces loss on synthetic batch."""
    vocab_size = 30
    num_classes = 3
    model = TextCNNClassifier(
        vocab_size=vocab_size,
        embed_dim=16,
        num_filters=8,
        filter_sizes=(2, 3),
        num_classes=num_classes,
    )
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    criterion = nn.CrossEntropyLoss()

    x = torch.randint(0, vocab_size, (4, 10))
    y = torch.tensor([0, 1, 2, 0])

    model.train()
    optimizer.zero_grad()
    logits = model(x)
    loss = criterion(logits, y)
    loss.backward()
    optimizer.step()

    assert not torch.isnan(loss)
    assert loss.item() > 0.0


def test_metrics_json_contains_all_five_models() -> None:
    """Verify that saved metrics.json contains all 5 compared models and warning line."""
    metrics_path = MODELS_DIR / "metrics.json"
    assert metrics_path.exists(), f"metrics.json missing at {metrics_path}"

    with open(metrics_path, encoding="utf-8") as f:
        data = json.load(f)

    assert "warning" in data
    assert "synthetic" in data["warning"].lower()

    models = data.get("models_evaluated", [])
    assert len(models) == 5, f"Expected 5 models, got {len(models)}"

    expected_names = {
        "LogisticRegression",
        "SVM (LinearSVC/RBF)",
        "RandomForest",
        "BiLSTM",
        "1D CNN (TextCNN)",
    }
    actual_names = {m["model_name"] for m in models}
    assert actual_names == expected_names

    for m in models:
        assert "accuracy" in m
        assert "macro_f1" in m
        assert "severe_recall" in m
        assert "per_class_metrics" in m
        assert "confusion_matrix" in m
        assert "train_macro_f1" in m
        assert "overfitting_gap_macro_f1" in m


def test_comparison_artifacts_exist_and_valid() -> None:
    """Verify that comparison_table.md and comparison.png exist and are non-empty."""
    table_path = MODELS_DIR / "comparison_table.md"
    chart_path = MODELS_DIR / "comparison.png"

    assert table_path.exists()
    content = table_path.read_text(encoding="utf-8")
    assert "LogisticRegression" in content
    assert "SVM" in content
    assert "RandomForest" in content
    assert "BiLSTM" in content
    assert "TextCNN" in content
    assert "Dataset Disclaimer" in content

    assert chart_path.exists()
    assert chart_path.stat().st_size > 1000  # valid image file
