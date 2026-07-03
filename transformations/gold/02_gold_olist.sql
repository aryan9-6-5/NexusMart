-- Olist Gold analytical aggregates
-- Builds delivery metrics by state for logistics views

CREATE OR REPLACE VIEW fact_orders AS 
SELECT * FROM read_parquet('{silver_olist}/fact_orders.parquet');

-- Average delivery days by Brazilian state
COPY (
    SELECT 
        state,
        AVG(delivery_days) AS avg_delivery_days,
        COUNT(*) AS order_count
    FROM fact_orders
    WHERE delivery_days IS NOT NULL AND order_status = 'delivered'
    GROUP BY 1
    ORDER BY 2 ASC
) TO '{gold_olist}/delivery_by_state.parquet' (FORMAT PARQUET);
