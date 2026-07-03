"""
ML API – churn prediction and model monitoring endpoints.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.ml.churn import predict_churn, train_churn_model, MODEL_NAME
from backend.ml.registry import ModelRegistry
from backend.ml.monitor import get_performance_summary, check_drift

router = APIRouter(prefix="/api", tags=["Machine Learning"])


class ChurnRequest(BaseModel):
    purchase_frequency: int
    avg_monetary_value: float
    customer_age: int
    active_club_member: bool
    fashion_news_subscriber: bool


@router.post("/predict-churn")
def api_predict_churn(req: ChurnRequest):
    """Predict a customer's churn probability."""
    try:
        return predict_churn(
            purchase_frequency=req.purchase_frequency,
            avg_monetary_value=req.avg_monetary_value,
            customer_age=req.customer_age,
            active_club_member=req.active_club_member,
            fashion_news_subscriber=req.fashion_news_subscriber,
        )
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/models")
def list_models():
    """List all registered models with their latest metadata."""
    registry = ModelRegistry()
    return registry.list_models()


@router.get("/models/{name}/history")
def get_model_history(name: str):
    """Get full training history for a model."""
    return get_performance_summary(name)


@router.get("/models/{name}/drift")
def get_model_drift(name: str, threshold: float = 0.05):
    """Check for model drift."""
    report = check_drift(name, threshold)
    return {
        "model_name": report.model_name,
        "current_accuracy": report.current_accuracy,
        "baseline_accuracy": report.baseline_accuracy,
        "drift_detected": report.drift_detected,
        "drift_magnitude": report.drift_magnitude,
        "recommendation": report.recommendation,
        "history_length": report.history_length,
    }


@router.post("/models/{name}/retrain")
def retrain_model(name: str):
    """Trigger model retraining."""
    if name == MODEL_NAME:
        result = train_churn_model()
        return {"status": "success", **result}
    else:
        raise HTTPException(status_code=404, detail=f"Unknown model: {name}")
