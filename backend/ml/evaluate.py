"""Inspect and print model evaluation metrics and comparison tables."""

from __future__ import annotations

import json
from pathlib import Path

METRICS_PATH = Path(__file__).resolve().parent / "models" / "metrics.json"


def main() -> None:
    if not METRICS_PATH.exists():
        print(f"No metrics found at {METRICS_PATH}. Run train_distress.py first.")
        return

    with open(METRICS_PATH, encoding="utf-8") as f:
        data = json.load(f)

    print("=" * 80)
    print("MANN SAATHI — ML DISTRESS CLASSIFIER EVALUATION REPORT")
    print("=" * 80)
    print(f"Dataset:            {data.get('dataset')}")
    print(f"Selection Priority: {data.get('selection_priority')}")
    print(f"Selected Winner:    {data.get('selected_model')}")
    print("-" * 80)
    print(
        f"{'Model':<22} | {'Accuracy':<10} | {'Macro F1':<10} | {'Severe Recall':<15} | {'Severe F1':<10}"
    )
    print("-" * 80)

    for m in data.get("models_evaluated", []):
        name = m.get("model_name")
        acc = m.get("accuracy", 0.0)
        macro = m.get("macro_f1", 0.0)
        s_rec = m.get("severe_recall", 0.0)
        s_f1 = m.get("severe_f1", 0.0)
        winner_mark = " (WINNER)" if name == data.get("selected_model") else ""
        print(
            f"{name + winner_mark:<22} | {acc:<10.3f} | {macro:<10.3f} | {s_rec:<15.3f} | {s_f1:<10.3f}"
        )

    print("=" * 80)


if __name__ == "__main__":
    main()
