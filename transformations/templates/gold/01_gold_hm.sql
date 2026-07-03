-- H&M Gold analytical aggregates
-- Builds star schema aggregations and queries for H&M dashboard views

CREATE OR REPLACE VIEW sales_fact AS 
SELECT * FROM read_parquet('{silver_hm}/sales_fact.parquet/*/*/*.parquet');

-- Revenue by product group
COPY (
    SELECT 
        product_group_name,
        SUM(price) AS total_revenue,
        SUM(transaction_count) AS total_transactions,
        AVG(price) AS avg_price
    FROM sales_fact
    GROUP BY 1
    ORDER BY 2 DESC
) TO '{gold_hm}/revenue_by_group.parquet' (FORMAT PARQUET);

-- Monthly revenue trend
COPY (
    SELECT 
        sale_year,
        sale_month,
        SUM(price) AS monthly_revenue,
        SUM(transaction_count) AS monthly_transactions
    FROM sales_fact
    GROUP BY 1, 2
    ORDER BY 1, 2
) TO '{gold_hm}/monthly_trends.parquet' (FORMAT PARQUET);

-- Top 20 articles by revenue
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
) TO '{gold_hm}/top_articles.parquet' (FORMAT PARQUET);

-- Sales by channel
COPY (
    SELECT 
        sales_channel_id,
        SUM(price) AS revenue,
        COUNT(*) AS transactions
    FROM sales_fact
    GROUP BY 1
) TO '{gold_hm}/sales_by_channel.parquet' (FORMAT PARQUET);
