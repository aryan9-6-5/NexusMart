"""
Phase 4 - Gold analytical aggregates
Revenue trends, top products, etc.
"""

from pathlib import Path
import duckdb

BASE = Path(__file__).parent.parent
SILVER = BASE / "data" / "silver" / "hm"
GOLD = BASE / "data" / "gold" / "hm"
GOLD.mkdir(parents=True, exist_ok=True)

def create_gold_queries():
    con = duckdb.connect()

    con.execute(f"CREATE OR REPLACE VIEW sales_fact AS SELECT * FROM read_parquet('{SILVER}/sales_fact.parquet/*/*/*.parquet')")

    # Revenue by product group
    con.execute(f"""
        COPY (
            SELECT 
                product_group_name,
                SUM(price) AS total_revenue,
                SUM(transaction_count) AS total_transactions,
                AVG(price) AS avg_price
            FROM sales_fact
            GROUP BY 1
            ORDER BY 2 DESC
        ) TO '{GOLD}/revenue_by_group.parquet' (FORMAT PARQUET)
    """)

    # Monthly revenue trend
    con.execute(f"""
        COPY (
            SELECT 
                sale_year,
                sale_month,
                SUM(price) AS monthly_revenue,
                SUM(transaction_count) AS monthly_transactions
            FROM sales_fact
            GROUP BY 1, 2
            ORDER BY 1, 2
        ) TO '{GOLD}/monthly_trends.parquet' (FORMAT PARQUET)
    """)

    # Top 20 articles by revenue
    con.execute(f"""
        COPY (
            SELECT 
                article_id,
                product_group_name,
                index_name,
                SUM(price) AS total_revenue,
                COUNT(*) AS sales_count
            FROM sales_fact
            GROUP BY 1, 2, 3
            ORDER BY 4 DESC
            LIMIT 20
        ) TO '{GOLD}/top_articles.parquet' (FORMAT PARQUET)
    """)

    # Sales by channel
    con.execute(f"""
        COPY (
            SELECT 
                sales_channel_id,
                SUM(price) AS revenue,
                COUNT(*) AS transactions
            FROM sales_fact
            GROUP BY 1
        ) TO '{GOLD}/sales_by_channel.parquet' (FORMAT PARQUET)
    """)

    # Olist example: Avg delivery by state
    olist_silver = BASE / "data" / "silver" / "olist"
    olist_gold = BASE / "data" / "gold" / "olist"
    olist_gold.mkdir(parents=True, exist_ok=True)
    con.execute(f"CREATE OR REPLACE VIEW fact_orders AS SELECT * FROM read_parquet('{olist_silver}/fact_orders.parquet')")
    con.execute(f"""
        COPY (
            SELECT 
                state,
                AVG(delivery_days) AS avg_delivery_days,
                COUNT(*) AS order_count
            FROM fact_orders
            WHERE delivery_days IS NOT NULL AND order_status = 'delivered'
            GROUP BY 1
            ORDER BY 2 ASC
        ) TO '{olist_gold}/delivery_by_state.parquet' (FORMAT PARQUET)
    """)

    print("Gold queries created!")

if __name__ == "__main__":
    create_gold_queries()