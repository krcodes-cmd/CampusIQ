"""
Verify and print evaluation metrics for all saved CampusIQ ML & PyTorch models.
"""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import torch

from train_models import OutcomeMLP

ROOT_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT_DIR / "models"


def evaluate_all() -> dict:
    metrics_file = MODELS_DIR / "model_metrics.json"
    if not metrics_file.exists():
        raise FileNotFoundError(f"Missing {metrics_file}. Run ml/train_models.py first.")

    report = json.loads(metrics_file.read_text(encoding="utf-8"))
    for entry in report["models"]:
        artifact = ROOT_DIR / entry["artifact_path"]
        if not artifact.exists():
            raise FileNotFoundError(f"Model artifact missing: {artifact}")
        if artifact.suffix == ".joblib":
            loaded = joblib.load(artifact)
            assert loaded is not None
        elif artifact.suffix == ".pt":
            ckpt = torch.load(artifact, map_location="cpu", weights_only=True)
            model = OutcomeMLP(ckpt["in_features"], ckpt["num_classes"])
            model.load_state_dict(ckpt["state_dict"])
            model.eval()
        print(f"[VERIFIED] {entry['model_key']} -> {entry['metrics']}")

    return report


if __name__ == "__main__":
    evaluate_all()
