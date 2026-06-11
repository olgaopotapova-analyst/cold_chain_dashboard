CREATE SCHEMA IF NOT EXISTS sem;

CREATE OR REPLACE VIEW sem.mart_claims_daily AS
SELECT
    CAST(claim_date AS DATE) AS full_date,
    store_name,
    vendor_name,
    sku_name,
    claim_type,
    store_code,
    store_format_bucket,
    COUNT(*) AS claims_cnt,
    SUM(claim_qty) AS claim_qty
FROM stg.claims_raw
WHERE claim_date IS NOT NULL
GROUP BY 1,2,3,4,5,6,7;