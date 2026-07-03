"""
Phase 3 - Silver layer for Olist
Enriched tables (e.g., products with translations, orders with customers)
"""

from pathlib import Path
import duckdb

BASE = Path(__file__).parent.parent
BRONZE = BASE / "data" / "bronze" / "olist"
SILVER = BASE / "data" / "silver" / "olist"
SILVER.mkdir(parents=True, exist_ok=True)

def create_olist_silver():
    con = duckdb.connect()

    # Register views
    con.execute(f"""
        CREATE OR REPLACE VIEW orders AS SELECT * FROM read_parquet('{BRONZE}/olist_orders_dataset.parquet');
        CREATE OR REPLACE VIEW customers AS SELECT * FROM read_parquet('{BRONZE}/olist_customers_dataset.parquet');
        CREATE OR REPLACE VIEW items AS SELECT * FROM read_parquet('{BRONZE}/olist_order_items_dataset.parquet');
        CREATE OR REPLACE VIEW products AS SELECT * FROM read_parquet('{BRONZE}/olist_products_dataset.parquet');
        CREATE OR REPLACE VIEW translations AS SELECT * FROM read_parquet('{BRONZE}/product_category_name_translation.parquet');
        CREATE OR REPLACE VIEW geo AS SELECT * FROM read_parquet('{BRONZE}/olist_geolocation_dataset.parquet');
    """)

    # Enriched products
    con.execute(f"""
        COPY (
            SELECT p.*, t.product_category_name_english AS category_english
            FROM products p
            LEFT JOIN translations t ON p.product_category_name = t.product_category_name
        ) TO '{SILVER}/dim_products.parquet' (FORMAT PARQUET, COMPRESSION ZSTD)
    """)

    # Enriched orders fact (with delivery time, customer state)
    con.execute(f"""
        COPY (
            SELECT 
                o.order_id,
                o.customer_id,
                o.order_status,
                o.order_purchase_timestamp,
                o.order_approved_at,
                o.order_delivered_carrier_date,
                o.order_delivered_customer_date,
                o.order_estimated_delivery_date,
                datediff('day', o.order_purchase_timestamp, o.order_delivered_customer_date) AS delivery_days,
                c.customer_state AS state,
                c.customer_city AS city
            FROM orders o
            JOIN customers c ON o.customer_id = c.customer_id
        ) TO '{SILVER}/fact_orders.parquet' (FORMAT PARQUET, COMPRESSION ZSTD)
    """)

    print("Olist silver layer created!")

if __name__ == "__main__":
    create_olist_silver()