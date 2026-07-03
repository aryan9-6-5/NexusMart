"""
Pipeline API – trigger and monitor ETL pipeline execution.
"""

import threading
from fastapi import APIRouter
from backend.pipeline.orchestrator import get_orchestrator
from backend.pipeline.bronze import run_bronze
from backend.pipeline.silver import run_silver
from backend.pipeline.gold import run_gold
from backend.ml.churn import train_churn_model
from backend.ml.recommendations import create_recommendations

router = APIRouter(prefix="/api", tags=["Pipeline"])


def _run_full_pipeline():
    """Run the complete ETL pipeline in sequence."""
    orchestrator = get_orchestrator()
    stages = [
        ("Bronze Layer (Ingest Raw Data)", run_bronze),
        ("Silver Layer (Clean & Enrich)", run_silver),
        ("Gold Layer (Analytics Aggregations)", run_gold),
        ("ML: Train Churn Model", train_churn_model),
        ("ML: Build Recommendations", create_recommendations),
    ]
    orchestrator.run(stages)


@router.post("/run-pipeline")
def trigger_pipeline():
    """Trigger the full data pipeline as a background task."""
    orchestrator = get_orchestrator()

    if orchestrator.is_running:
        return {"status": "already_running", "message": "Pipeline is currently executing."}

    thread = threading.Thread(target=_run_full_pipeline, daemon=True)
    thread.start()

    return {"status": "started", "message": "Pipeline execution initiated."}


@router.get("/pipeline-status")
def get_pipeline_status():
    """Get current pipeline execution status with stage-level detail."""
    orchestrator = get_orchestrator()
    return orchestrator.state.to_dict()
