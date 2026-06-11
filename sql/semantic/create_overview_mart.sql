CREATE SCHEMA IF NOT EXISTS sem;

CREATE OR REPLACE VIEW sem.mart_overview_daily AS
WITH sales AS (
    SELECT
        event_date AS full_date,
        store_name,
        format_name,
        region_name,
        group_name,
        subgroup_name,
        sku_name,
        sku_id,
        is_withdrawn,
        sales_qty,
        sales_amount_vat AS revenue_amount_vat,
        sales_amount_no_vat AS revenue_amount_no_vat,
        margin_amount_vat,
        margin_amount_no_vat,
        writeoff_expiry_qty,
        writeoff_quality_qty,
        writeoff_total_qty,
        writeoff_expiry_cost_vat,
        writeoff_quality_cost_vat,
        writeoff_total_cost_vat,
        zc_sales_qty_online,
        zc_sales_qty_offline,
        zc_sales_qty_total,
        zc_sales_amount_online,
        zc_sales_amount_offline,
        zc_sales_amount_total,
        zc_loss_amount,
        source_file_name,
        load_ts,
        regexp_extract(trim(store_name), '^([0-9]+)', 1) AS store_code
    FROM stg.sales_raw
    WHERE event_date IS NOT NULL
),
claims AS (
    SELECT
        full_date,
        store_name,
        vendor_name,
        sku_name,
        store_code,
        SUM(claims_cnt) AS claims_cnt,
        SUM(claim_qty) AS claim_qty
    FROM sem.mart_claims_daily
    GROUP BY 1,2,3,4,5
),
joined AS (
    SELECT
        COALESCE(s.full_date, c.full_date) AS full_date,
        COALESCE(s.store_name, c.store_name) AS store_name,
        COALESCE(s.store_code, c.store_code) AS store_code,
        s.format_name,
        s.region_name,
        s.group_name,
        s.subgroup_name,
        COALESCE(s.sku_name, c.sku_name) AS sku_name,
        s.sku_id,
        s.is_withdrawn,
        c.vendor_name,

        COALESCE(s.sales_qty, 0) AS sales_qty,
        COALESCE(s.revenue_amount_vat, 0) AS revenue_amount_vat,
        COALESCE(s.revenue_amount_no_vat, 0) AS revenue_amount_no_vat,
        COALESCE(s.margin_amount_vat, 0) AS margin_amount_vat,
        COALESCE(s.margin_amount_no_vat, 0) AS margin_amount_no_vat,

        COALESCE(s.writeoff_expiry_qty, 0) AS writeoff_expiry_qty,
        COALESCE(s.writeoff_quality_qty, 0) AS writeoff_quality_qty,
        COALESCE(s.writeoff_total_qty, 0) AS writeoff_total_qty,

        COALESCE(s.writeoff_expiry_cost_vat, 0) AS writeoff_expiry_cost_vat,
        COALESCE(s.writeoff_quality_cost_vat, 0) AS writeoff_quality_cost_vat,
        COALESCE(s.writeoff_total_cost_vat, 0) AS writeoff_total_cost_vat,

        COALESCE(s.zc_sales_qty_online, 0) AS zc_sales_qty_online,
        COALESCE(s.zc_sales_qty_offline, 0) AS zc_sales_qty_offline,
        COALESCE(s.zc_sales_qty_total, 0) AS zc_sales_qty_total,
        COALESCE(s.zc_sales_amount_online, 0) AS zc_sales_amount_online,
        COALESCE(s.zc_sales_amount_offline, 0) AS zc_sales_amount_offline,
        COALESCE(s.zc_sales_amount_total, 0) AS zc_sales_amount_total,
        COALESCE(s.zc_loss_amount, 0) AS zc_loss_amount,

        COALESCE(c.claims_cnt, 0) AS claims_cnt,
        COALESCE(c.claim_qty, 0) AS claim_qty,

        CASE
            WHEN COALESCE(s.sales_qty, 0) = 0 THEN 0
            ELSE COALESCE(c.claims_cnt, 0) * 10000.0 / s.sales_qty
        END AS claims_per_10k_sales,

        s.source_file_name,
        s.load_ts
    FROM sales s
    FULL OUTER JOIN claims c
        ON s.full_date = c.full_date
       AND COALESCE(s.store_code, '') = COALESCE(c.store_code, '')
       AND lower(trim(s.sku_name)) = lower(trim(c.sku_name))
)
SELECT
    j.*,
    d.store_format_raw,
    d.bucket_ds_vs
FROM joined j
LEFT JOIN sem.dim_store d
    ON TRIM(j.store_code) = TRIM(d.store_code);
