-- H&M Silver Transformation
-- Reads from Bronze layer, cleans, joins, and writes to Silver partitioned Parquet

CREATE OR REPLACE VIEW raw_transactions AS
SELECT * FROM read_parquet('{bronze_hm}/transactions/*/*.parquet');

CREATE OR REPLACE VIEW raw_articles AS
SELECT * FROM read_parquet('{bronze_hm}/articles.parquet');

CREATE OR REPLACE VIEW raw_customers AS
SELECT * FROM read_parquet('{bronze_hm}/customers.parquet');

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
        
    FROM raw_transactions t
    INNER JOIN raw_articles a   ON t.article_id = a.article_id
    LEFT  JOIN raw_customers c  ON t.customer_id = c.customer_id
) TO '{silver_hm}/sales_fact.parquet'
(
    FORMAT PARQUET,
    PARTITION_BY (sale_year, sale_month),
    COMPRESSION ZSTD,
    OVERWRITE 1
);

COPY (SELECT DISTINCT product_group_name FROM raw_articles) 
TO '{silver_hm}/dim_product_groups.parquet' (FORMAT PARQUET);

COPY (SELECT DISTINCT index_name, index_group_name FROM raw_articles) 
TO '{silver_hm}/dim_index.parquet' (FORMAT PARQUET);
