"""
Phase 2 - Silver layer for H&M
Creates main sales_fact table + some dimension tables
"""

from pathlib import Path
import duckdb

BASE = Path(__file__).parent.parent
BRONZE = BASE / "data" / "bronze" / "hm"
SILVER = BASE / "data" / "silver" / "hm"

SILVER.mkdir(parents=True, exist_ok=True)

def create_hm_silver():
    print("Starting H&M Silver layer creation...")

    con = duckdb.connect()

    # Register partitioned transactions + dimensions
    con.execute(f"""
        CREATE OR REPLACE VIEW transactions AS
        SELECT * FROM read_parquet('{BRONZE}/transactions/*/*.parquet');

        CREATE OR REPLACE VIEW articles AS
        SELECT * FROM read_parquet('{BRONZE}/articles.parquet');

        CREATE OR REPLACE VIEW customers AS
        SELECT * FROM read_parquet('{BRONZE}/customers.parquet');
    """)

    print("Views registered. Now building sales_fact... (this will take 3–15 minutes)")

    # Main analytical fact table
    con.execute(f"""
        COPY (
            SELECT
                t.t_dat,
                year(t.t_dat)                           AS sale_year,
                month(t.t_dat)                          AS sale_month,
                week(t.t_dat)                           AS sale_week,
                quarter(t.t_dat)                        AS sale_quarter,
                
                t.customer_id,
                t.article_id,
                t.sales_channel_id,
                t.price,
                
                -- Article dimensions
                a.product_code,
                a.product_type_name,
                a.product_group_name,
                a.graphical_appearance_name,
                a.colour_group_name,
                a.perceived_colour_value_name,
                a.department_name,
                a.index_name,
                a.index_group_name,
                a.section_name,
                a.garment_group_name,
                
                -- Customer dimensions (cleaned)
                CASE 
                    WHEN c.age IS NULL OR c.age < 15 OR c.age > 100 THEN 999
                    ELSE c.age 
                END AS customer_age,
                
                COALESCE(c.club_member_status, 'NONE') AS club_member_status,
                COALESCE(c.fashion_news_frequency, 'NONE') AS fashion_news_frequency,
                
                -- Simple derived flags
                1                                       AS transaction_count,
                CASE WHEN t.price > 0.05 THEN 1 ELSE 0 END AS is_full_price
                
            FROM transactions t
            INNER JOIN articles a   ON t.article_id = a.article_id
            LEFT  JOIN customers c  ON t.customer_id = c.customer_id
        ) TO '{SILVER}/sales_fact.parquet'
        (
            FORMAT PARQUET,
            PARTITION_BY (sale_year, sale_month),
            COMPRESSION ZSTD,
            OVERWRITE 1
        )
    """)

    print("Sales fact table created successfully!")
    print(f"Location: {SILVER}/sales_fact.parquet")
    print("You should now see year=2018/month=9 folders etc.")

    # Optional: small dimension tables (can be useful later)
    con.execute(f"""
        COPY (SELECT DISTINCT product_group_name FROM articles) 
        TO '{SILVER}/dim_product_groups.parquet' (FORMAT PARQUET);
        
        COPY (SELECT DISTINCT index_name, index_group_name FROM articles) 
        TO '{SILVER}/dim_index.parquet' (FORMAT PARQUET);
    """)

    print("Silver layer for H&M completed.")


if __name__ == "__main__":
    create_hm_silver()