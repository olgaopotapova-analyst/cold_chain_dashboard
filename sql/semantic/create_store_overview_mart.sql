CREATE SCHEMA IF NOT EXISTS sem;

CREATE OR REPLACE VIEW sem.mart_store_overview_daily AS
WITH sales_store_day AS (
    SELECT
        event_date AS full_date,
        regexp_extract(trim(store_name), '^([0-9]+)', 1) AS store_code,
        store_name,
        SUM(sales_qty) AS sales_qty,
        SUM(sales_amount_vat) AS revenue_amount_vat,
        SUM(margin_amount_vat) AS margin_amount_vat
    FROM stg.sales_raw
    WHERE event_date IS NOT NULL
    GROUP BY 1,2,3
),
claims_store_day AS (
    SELECT
        full_date,
        store_code,
        store_name,
        SUM(claims_cnt) AS claims_cnt,
        SUM(claim_qty) AS claim_qty
    FROM sem.mart_claims_daily
    GROUP BY 1,2,3
),
joined AS (
    SELECT
        COALESCE(c.full_date, s.full_date) AS full_date,
        COALESCE(c.store_code, s.store_code) AS store_code,
        COALESCE(c.store_name, s.store_name) AS store_name,
        COALESCE(c.claims_cnt, 0) AS claims_cnt,
        COALESCE(c.claim_qty, 0) AS claim_qty,
        COALESCE(s.sales_qty, 0) AS sales_qty,
        COALESCE(s.revenue_amount_vat, 0) AS revenue_amount_vat,
        COALESCE(s.margin_amount_vat, 0) AS margin_amount_vat
    FROM claims_store_day c
    FULL OUTER JOIN sales_store_day s
        ON c.full_date = s.full_date
       AND COALESCE(c.store_code, '') = COALESCE(s.store_code, '')
)
SELECT
    j.full_date,
    j.store_code,
    COALESCE(d.store_name, j.store_name) AS store_name,
    d.store_format_raw,
    d.bucket_ds_vs,
    d.region_name,
    j.claims_cnt,
    j.claim_qty,
    j.sales_qty,
    j.revenue_amount_vat,
    j.margin_amount_vat,
    CASE
        WHEN COALESCE(j.sales_qty, 0) = 0 THEN 0
        ELSE j.claims_cnt * 10000.0 / j.sales_qty
    END AS claims_per_10k_sales
FROM joined j
LEFT JOIN sem.dim_store d
    ON TRIM(j.store_code) = TRIM(d.store_code);