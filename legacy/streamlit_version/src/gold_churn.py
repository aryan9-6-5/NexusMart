"""
Phase 5 - Gold churn prediction
Simple logistic regression on RFM + customer features
"""

from pathlib import Path
import duckdb
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
import joblib

BASE = Path(__file__).parent.parent
SILVER = BASE / "data" / "silver" / "hm"
GOLD = BASE / "data" / "gold" / "hm"

def train_churn_model():
    con = duckdb.connect()
    con.execute(f"CREATE OR REPLACE VIEW sales_fact AS SELECT * FROM read_parquet('{SILVER}/sales_fact.parquet/*/*/*.parquet')")

    # Prepare features (RFM + demo)
    df = con.execute("""
        WITH customer_rfm AS (
            SELECT
                customer_id,
                MAX(t_dat) AS last_purchase,
                datediff('day', MAX(t_dat), CAST('2020-09-22' AS DATE)) AS recency_days,  -- Dataset end date
                COUNT(*) AS frequency,
                AVG(price) AS avg_monetary,
                SUM(price) AS total_monetary,
                customer_age,
                CASE WHEN club_member_status = 'ACTIVE' THEN 1 ELSE 0 END AS is_club_active,
                CASE WHEN fashion_news_frequency = 'REGULARLY' THEN 1 ELSE 0 END AS news_regular
            FROM sales_fact
            GROUP BY customer_id, customer_age, club_member_status, fashion_news_frequency
            HAVING frequency >= 2  -- Meaningful customers
        )
        SELECT *,
            CASE WHEN recency_days > 90 THEN 1 ELSE 0 END AS churned  -- Churn if inactive >90 days
        FROM customer_rfm
    """).df()

    features = ['frequency', 'avg_monetary', 'customer_age', 'is_club_active', 'news_regular']
    X = df[features]
    y = df['churned']

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    model = LogisticRegression(max_iter=1000)
    model.fit(X_train, y_train)

    preds = model.predict(X_test)
    acc = accuracy_score(y_test, preds)
    print(f"Churn model accuracy: {acc:.3f}")
    print(classification_report(y_test, preds))

    joblib.dump(model, GOLD / 'churn_model.pkl')
    print("Churn model saved!")

if __name__ == "__main__":
    train_churn_model()