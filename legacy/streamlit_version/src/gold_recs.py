"""
Phase 6 - Gold recommendations
Top 5 most popular articles per product group (by total revenue)
"""

from pathlib import Path
import duckdb

BASE = Path(__file__).parent.parent
SILVER = BASE / "data" / "silver" / "hm"
GOLD = BASE / "data" / "gold" / "hm"
GOLD.mkdir(parents=True, exist_ok=True)

def create_recommendations():
    con = duckdb.connect()
    
    con.execute(f"""
        CREATE OR REPLACE VIEW sales_fact AS 
        SELECT * FROM read_parquet('{SILVER}/sales_fact.parquet/*/*/*.parquet')
    """)

    # Use CTE + window function in SELECT, then filter in outer query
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
        ) TO '{GOLD}/popular_recs.parquet' (FORMAT PARQUET, COMPRESSION ZSTD)
    """)

    print("Basic popularity-based recommendations created!")
    print(f"File saved: {GOLD}/popular_recs.parquet")

if __name__ == "__main__":
    create_recommendations()