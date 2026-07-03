"""
Recommendation Engine – popularity-based product recommendations.
Refactored from legacy gold_recs.py.
"""

from backend.config import get_settings
from backend.utils.db import get_connection
from backend.utils.logger import get_logger

log = get_logger("ml.recommendations")


def create_recommendations() -> dict:
    """
    Build popularity-based recommendations (top 5 articles per product group).
    Returns dict for pipeline orchestrator.
    """
    settings = get_settings()
    silver = settings.SILVER_HM
    gold = settings.GOLD_HM
    gold.mkdir(parents=True, exist_ok=True)

    sales_fact = silver / "sales_fact.parquet"
    if not sales_fact.exists():
        log.warning("H&M sales_fact not found – cannot build recommendations")
        return {"rows_processed": 0, "message": "Sales data not available"}

    log.info("Building popularity-based recommendations...")

    with get_connection() as con:
        con.execute(f"""
            CREATE OR REPLACE VIEW sales_fact AS
            SELECT * FROM read_parquet('{silver}/sales_fact.parquet/*/*/*.parquet')
        """)

        con.execute(f"""
            COPY (
                WITH ranked AS (
                    SELECT
                        product_group_name,
                        article_id,
                        SUM(price) AS revenue,
                        ROW_NUMBER() OVER (
                            PARTITION BY product_group_name
                            ORDER BY SUM(price) DESC
                        ) AS rank
                    FROM sales_fact
                    GROUP BY product_group_name, article_id
                )
                SELECT
                    product_group_name,
                    article_id,
                    rank,
                    revenue
                FROM ranked
                WHERE rank <= 5
                ORDER BY product_group_name, rank
            ) TO '{gold}/popular_recs.parquet' (FORMAT PARQUET, COMPRESSION ZSTD)
        """)

        result = con.execute(f"SELECT COUNT(*) FROM read_parquet('{gold}/popular_recs.parquet')").fetchone()
        row_count = result[0] if result else 0

    log.info(f"Recommendations created: {row_count:,} entries")
    return {"rows_processed": row_count, "message": f"Created {row_count} recommendations"}
