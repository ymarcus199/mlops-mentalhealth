"""Isolated MLflow experiment tracking, artifact integrity, and Model Registry tests."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import joblib
import mlflow
import numpy as np
from mlflow.tracking import MlflowClient
from sklearn.neural_network import MLPClassifier


def test_mlflow_tracking_artifact_integrity_and_registry(tmp_path: Path) -> None:
    """Verify MLflow experiment, params/metrics, artifact SHA-256, reload, and Model Registry."""
    tracking_db = tmp_path / "mlflow_test.db"
    artifact_root = tmp_path / "mlruns_test"
    artifact_root.mkdir(parents=True, exist_ok=True)
    tracking_uri = f"sqlite:///{tracking_db.as_posix()}"

    mlflow.set_tracking_uri(tracking_uri)
    client = MlflowClient(tracking_uri=tracking_uri)
    exp_id = client.create_experiment(
        "Sahhay-Test-Experiments",
        artifact_location=artifact_root.as_uri(),
    )

    # Train a tiny synthetic MLPClassifier matching Sahhay's 768-d input contract
    rng = np.random.default_rng(42)
    x_synth = rng.normal(size=(12, 8))
    y_synth = np.array([0, 1, 2] * 4)
    clf = MLPClassifier(hidden_layer_sizes=(8,), max_iter=20, random_state=42).fit(x_synth, y_synth)

    local_dir = tmp_path / "local_model"
    local_dir.mkdir()
    model_path = local_dir / "muril_classifier.joblib"
    cfg_path = local_dir / "config.json"
    joblib.dump({"classifier": clf, "id2label": {0: "low", 1: "moderate", 2: "severe"}}, model_path)
    cfg_path.write_text(json.dumps({"model_type": "mlp", "seed": 42}), encoding="utf-8")
    expected_sha = hashlib.sha256(model_path.read_bytes()).hexdigest()

    mlflow.set_experiment("Sahhay-Test-Experiments")
    with mlflow.start_run(experiment_id=exp_id, run_name="isolated-test-run") as run:
        mlflow.log_params({"seed": 42, "max_length": 128, "train_sha256": "abc123"})
        mlflow.log_metrics({"val_accuracy": 0.7876, "val_macro_f1": 0.7865})
        mlflow.set_tags({"project": "Sahhay", "git_commit": "5a618ec"})
        mlflow.log_artifact(str(model_path), artifact_path="model")
        mlflow.log_artifact(str(cfg_path), artifact_path="model")
        run_id = run.info.run_id

    # Re-instantiate client to verify SQLite persistence across restarts
    client2 = MlflowClient(tracking_uri=tracking_uri)
    fetched = client2.get_run(run_id)
    assert fetched.info.status == "FINISHED"
    assert fetched.data.params["seed"] == "42"
    assert abs(fetched.data.metrics["val_macro_f1"] - 0.7865) < 1e-6
    assert fetched.data.tags["git_commit"] == "5a618ec"

    # Download artifact, verify SHA-256, and load model
    dl_dir = tmp_path / "downloaded"
    dl_model = Path(client2.download_artifacts(run_id, "model/muril_classifier.joblib", str(dl_dir)))
    assert hashlib.sha256(dl_model.read_bytes()).hexdigest() == expected_sha
    loaded = joblib.load(dl_model)
    probs = loaded["classifier"].predict_proba(x_synth[:1])
    assert probs.shape == (1, 3)

    # Verify MLflow Model Registry registration and controlled alias promotion
    reg_name = "Sahhay-Test-Classifier"
    client2.create_registered_model(reg_name, description="Isolated Sahhay test model")
    mv = client2.create_model_version(
        name=reg_name,
        source=f"{fetched.info.artifact_uri}/model",
        run_id=run_id,
        tags={"artifact_sha256": expected_sha},
    )
    client2.set_registered_model_alias(reg_name, "candidate", mv.version)
    cand = client2.get_model_version_by_alias(reg_name, "candidate")
    assert cand.version == mv.version
    assert cand.run_id == run_id

    # Explicit controlled promotion
    client2.set_registered_model_alias(reg_name, "production", mv.version)
    prod = client2.get_model_version_by_alias(reg_name, "production")
    assert prod.version == mv.version
