"""
Model Registry – saves and loads models with full metadata tracking.
Every training run is versioned with accuracy, features, and timestamps.
"""

from __future__ import annotations
import json
import time
from pathlib import Path
from dataclasses import dataclass, field, asdict
from datetime import datetime
from backend.config import get_settings
from backend.utils.logger import get_logger

log = get_logger("ml.registry")


@dataclass
class ModelMetadata:
    """Metadata for a trained model version."""
    name: str
    version: int
    trained_at: str
    accuracy: float
    precision: float = 0.0
    recall: float = 0.0
    f1_score: float = 0.0
    features: list[str] = field(default_factory=list)
    training_rows: int = 0
    hyperparameters: dict = field(default_factory=dict)
    model_file: str = ""
    training_duration_seconds: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)


class ModelRegistry:
    """Manages model versions with metadata persistence."""

    def __init__(self, base_dir: Path | None = None):
        self.base_dir = base_dir or get_settings().MODELS_DIR

    def _model_dir(self, name: str) -> Path:
        d = self.base_dir / name
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _metadata_file(self, name: str) -> Path:
        return self._model_dir(name) / "history.json"

    def save_metadata(self, metadata: ModelMetadata) -> None:
        """Append a training run to the model's history."""
        history = self.get_history(metadata.name)
        history.append(metadata.to_dict())

        meta_file = self._metadata_file(metadata.name)
        with open(meta_file, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2, default=str)

        log.info(f"Saved model metadata: {metadata.name} v{metadata.version} (acc={metadata.accuracy:.3f})")

    def get_history(self, name: str) -> list[dict]:
        """Get all training runs for a model."""
        meta_file = self._metadata_file(name)
        if not meta_file.exists():
            return []
        with open(meta_file, "r", encoding="utf-8") as f:
            return json.load(f)

    def get_latest(self, name: str) -> dict | None:
        """Get the latest training run metadata."""
        history = self.get_history(name)
        return history[-1] if history else None

    def get_next_version(self, name: str) -> int:
        """Get the next version number for a model."""
        history = self.get_history(name)
        if not history:
            return 1
        return max(h.get("version", 0) for h in history) + 1

    def get_model_path(self, name: str, version: int | None = None) -> Path:
        """Get the file path for a model version."""
        if version is None:
            latest = self.get_latest(name)
            version = latest["version"] if latest else 1
        return self._model_dir(name) / f"model_v{version}.pkl"

    def list_models(self) -> list[dict]:
        """List all models with their latest metadata."""
        models = []
        if not self.base_dir.exists():
            return models

        for d in self.base_dir.iterdir():
            if d.is_dir() and (d / "history.json").exists():
                latest = self.get_latest(d.name)
                if latest:
                    models.append({
                        "name": d.name,
                        "latest_version": latest.get("version", 0),
                        "latest_accuracy": latest.get("accuracy", 0),
                        "trained_at": latest.get("trained_at", ""),
                        "total_versions": len(self.get_history(d.name)),
                    })
        return models
