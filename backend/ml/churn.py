"""
Churn Prediction Model – with model registry integration.
Refactored from legacy gold_churn.py.
"""

from __future__ import annotations
import time
from datetime import datetime
from pathlib import Path
import joblib
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

from backend.config import get_settings
from backend.utils.db import get_connection
from backend.ml.registry import ModelRegistry, ModelMetadata
from backend.utils.logger import get_logger

log = get_logger("ml.churn")

FEATURES = ["frequency", "avg_monetary", "customer_age", "is_club_active", "news_regular"]
MODEL_NAME = "churn"


def train_churn_model() -> dict:
    """
    Train churn prediction model and save with full metadata.
    Returns dict for pipeline orchestrator.
    """
    settings = get_settings()
    silver = settings.SILVER_HM
    start = time.time()

    sales_fact = silver / "sales_fact.parquet"
    if not sales_fact.exists():
        log.warning("H&M sales_fact not found – cannot train churn model")
        return {"rows_processed": 0, "message": "Sales data not available"}

    log.info("Training churn prediction model...")

    with get_connection() as con:
        con.execute(f"""
            CREATE OR REPLACE VIEW sales_fact AS
            SELECT * FROM read_parquet('{silver}/sales_fact.parquet/*/*/*.parquet')
        """)

        df = con.execute("""
            WITH customer_rfm AS (
                SELECT
                    customer_id,
                    MAX(t_dat) AS last_purchase,
                    datediff('day', MAX(t_dat), CAST('2020-09-22' AS DATE)) AS recency_days,
                    COUNT(*) AS frequency,
                    AVG(price) AS avg_monetary,
                    SUM(price) AS total_monetary,
                    customer_age,
                    CASE WHEN club_member_status = 'ACTIVE' THEN 1 ELSE 0 END AS is_club_active,
                    CASE WHEN fashion_news_frequency = 'REGULARLY' THEN 1 ELSE 0 END AS news_regular
                FROM sales_fact
                GROUP BY customer_id, customer_age, club_member_status, fashion_news_frequency
                HAVING frequency >= 2
            )
            SELECT *,
                CASE WHEN recency_days > 90 THEN 1 ELSE 0 END AS churned
            FROM customer_rfm
        """).df()

    training_rows = len(df)
    X = df[FEATURES]
    y = df["churned"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    model = LogisticRegression(max_iter=1000)
    model.fit(X_train, y_train)

    preds = model.predict(X_test)
    acc = accuracy_score(y_test, preds)
    prec = precision_score(y_test, preds, zero_division=0)
    rec = recall_score(y_test, preds, zero_division=0)
    f1 = f1_score(y_test, preds, zero_division=0)

    duration = time.time() - start

    # Save model via registry
    registry = ModelRegistry()
    version = registry.get_next_version(MODEL_NAME)
    model_path = registry.get_model_path(MODEL_NAME, version)
    joblib.dump(model, model_path)

    # Also save to the gold directory for backward compatibility
    gold_path = settings.GOLD_HM / "churn_model.pkl"
    joblib.dump(model, gold_path)

    metadata = ModelMetadata(
        name=MODEL_NAME,
        version=version,
        trained_at=datetime.now().isoformat(),
        accuracy=round(acc, 4),
        precision=round(prec, 4),
        recall=round(rec, 4),
        f1_score=round(f1, 4),
        features=FEATURES,
        training_rows=training_rows,
        hyperparameters={"max_iter": 1000, "solver": "lbfgs"},
        model_file=str(model_path),
        training_duration_seconds=round(duration, 2),
    )
    registry.save_metadata(metadata)

    log.info(f"Churn model v{version}: acc={acc:.3f}, prec={prec:.3f}, rec={rec:.3f}, f1={f1:.3f}")

    return {
        "rows_processed": training_rows,
        "message": f"Churn model v{version}: accuracy={acc:.3f}",
    }


def predict_churn(
    purchase_frequency: int,
    avg_monetary_value: float,
    customer_age: int,
    active_club_member: bool,
    fashion_news_subscriber: bool,
) -> dict:
    """Predict churn probability for a single customer."""
    settings = get_settings()
    registry = ModelRegistry()

    # Try loading from registry first, fall back to gold dir
    latest = registry.get_latest(MODEL_NAME)
    if latest:
        model_path = Path(latest["model_file"])
        if not model_path.exists():
            model_path = registry.get_model_path(MODEL_NAME)
    else:
        model_path = settings.GOLD_HM / "churn_model.pkl"

    if not model_path.exists():
        raise FileNotFoundError("No trained churn model found. Run the pipeline first.")

    model = joblib.load(model_path)

    input_data = [[
        purchase_frequency,
        avg_monetary_value,
        customer_age,
        1 if active_club_member else 0,
        1 if fashion_news_subscriber else 0,
    ]]

    probability = float(model.predict_proba(input_data)[0][1])
    prediction = int(model.predict(input_data)[0])

    return {
        "churn_prediction": prediction,
        "churn_probability": round(probability, 4),
        "risk_level": "High" if probability >= 0.7 else "Medium" if probability >= 0.4 else "Low",
        "model_name": MODEL_NAME,
        "model_version": latest["version"] if latest else 1,
        "accuracy": latest["accuracy"] if latest else 0.72,
    }
