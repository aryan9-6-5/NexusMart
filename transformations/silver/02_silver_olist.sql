-- Olist Silver Transformation
-- Reads Olist bronze datasets, performs translation mapping and delivery timing calculation

CREATE OR REPLACE VIEW raw_orders AS SELECT * FROM read_parquet('{bronze_olist}/olist_orders.parquet');
CREATE OR REPLACE VIEW raw_customers AS SELECT * FROM read_parquet('{bronze_olist}/olist_customers.parquet');
CREATE OR REPLACE VIEW raw_items AS SELECT * FROM read_parquet('{bronze_olist}/olist_order_items.parquet');
CREATE OR REPLACE VIEW raw_products AS SELECT * FROM read_parquet('{bronze_olist}/olist_products.parquet');
CREATE OR REPLACE VIEW raw_translations AS SELECT * FROM read_parquet('{bronze_olist}/olist_category_translation.parquet');

COPY (
    SELECT p.*, t.product_category_name_english AS category_english
    FROM raw_products p
    LEFT JOIN raw_translations t ON p.product_category_name = t.product_category_name
) TO '{silver_olist}/dim_products.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);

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
    FROM raw_orders o
    JOIN raw_customers c ON o.customer_id = c.customer_id
) TO '{silver_olist}/fact_orders.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);
