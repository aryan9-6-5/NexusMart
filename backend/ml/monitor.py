"""
Model Performance Monitor – tracks accuracy, drift, and health over time.
"""

from __future__ import annotations
from dataclasses import dataclass
from backend.ml.registry import ModelRegistry
from backend.utils.logger import get_logger

log = get_logger("ml.monitor")


@dataclass
class DriftReport:
    """Summary of model drift analysis."""
    model_name: str
    current_accuracy: float
    baseline_accuracy: float
    drift_detected: bool
    drift_magnitude: float
    recommendation: str
    history_length: int


def check_drift(model_name: str, threshold: float = 0.05) -> DriftReport:
    """
    Compare latest model accuracy against historical baseline.
    Drift is detected if accuracy dropped by more than threshold.
    """
    registry = ModelRegistry()
    history = registry.get_history(model_name)

    if len(history) < 2:
        return DriftReport(
            model_name=model_name,
            current_accuracy=history[-1]["accuracy"] if history else 0,
            baseline_accuracy=history[0]["accuracy"] if history else 0,
            drift_detected=False,
            drift_magnitude=0.0,
            recommendation="Need more training runs to detect drift",
            history_length=len(history),
        )

    baseline = history[0]["accuracy"]
    current = history[-1]["accuracy"]
    drift_mag = baseline - current
    drift_detected = drift_mag > threshold

    if drift_detected:
        recommendation = f"Model accuracy dropped by {drift_mag:.1%}. Consider retraining with fresh data."
    elif drift_mag > 0:
        recommendation = f"Slight accuracy decrease ({drift_mag:.1%}). Monitor closely."
    else:
        recommendation = "Model performance is stable or improving."

    return DriftReport(
        model_name=model_name,
        current_accuracy=current,
        baseline_accuracy=baseline,
        drift_detected=drift_detected,
        drift_magnitude=round(drift_mag, 4),
        recommendation=recommendation,
        history_length=len(history),
    )


def get_performance_summary(model_name: str) -> dict:
    """Get a summary of model performance over time."""
    registry = ModelRegistry()
    history = registry.get_history(model_name)

    if not history:
        return {"model_name": model_name, "message": "No training history"}

    accuracies = [h["accuracy"] for h in history]
    drift = check_drift(model_name)

    return {
        "model_name": model_name,
        "total_versions": len(history),
        "current_accuracy": accuracies[-1],
        "best_accuracy": max(accuracies),
        "worst_accuracy": min(accuracies),
        "average_accuracy": round(sum(accuracies) / len(accuracies), 4),
        "drift_detected": drift.drift_detected,
        "drift_magnitude": drift.drift_magnitude,
        "recommendation": drift.recommendation,
        "history": [
            {
                "version": h.get("version", i + 1),
                "accuracy": h["accuracy"],
                "precision": h.get("precision", 0),
                "recall": h.get("recall", 0),
                "f1_score": h.get("f1_score", 0),
                "trained_at": h.get("trained_at", ""),
                "training_rows": h.get("training_rows", 0),
            }
            for i, h in enumerate(history)
        ],
    }
