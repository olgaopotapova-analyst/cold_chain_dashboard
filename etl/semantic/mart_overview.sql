CREATE SCHEMA IF NOT EXISTS sem;

CREATE OR REPLACE VIEW sem.mart_overview_daily AS
SELECT
    d.full_date,
    d.week_start,
    d.month_start,

    s.store_key,
    s.store_name,
    s.format_name,
    CASE
        WHEN s.format_name = 'Даркстор' THEN 'ДС'
        WHEN s.format_name IN ('Вайтстор', 'Грейстор', 'Шмель', 'Жук') THEN 'ВС'
        ELSE 'Прочее'
    END AS format_group,
    CASE
        WHEN s.format_name IN ('Вайтстор', 'Грейстор', 'Шмель', 'Жук') THEN s.format_name
        ELSE NULL
    END AS vs_subformat,

    p.sku_key,
    p.sku_name,
    p.group_name,
    p.subgroup_name,
    p.vendor_name,
    COALESCE(p.is_withdrawn, FALSE) AS is_withdrawn,

    COALESCE(c.claim_cnt, 0) AS claim_cnt,
    COALESCE(sa.sales_qty, 0) AS sales_qty,
    COALESCE(sa.revenue_amount_vat, 0) AS revenue_amount_vat,
    COALESCE(sa.margin_amount_vat, 0) AS margin_amount_vat,
    COALESCE(sa.zc_sales_qty, 0) AS zc_sales_qty,
    COALESCE(sa.zc_sales_amount, 0) AS zc_sales_amount,
    COALESCE(w.writeoff_expiry_qty, 0) AS writeoff_expiry_qty,
    COALESCE(w.writeoff_expiry_cost_vat, 0) AS writeoff_expiry_cost_vat,
    COALESCE(w.writeoff_quality_qty, 0) AS writeoff_quality_qty,
    COALESCE(w.writeoff_quality_cost_vat, 0) AS writeoff_quality_cost_vat
FROM core.fact_base_grain bg
JOIN core.dim_date d
  ON d.date_key = bg.date_key
JOIN core.dim_store s
  ON s.store_key = bg.store_key
JOIN core.dim_sku p
  ON p.sku_key = bg.sku_key
LEFT JOIN core.agg_claims c
  ON c.date_key = bg.date_key
 AND c.store_key = bg.store_key
 AND c.sku_key = bg.sku_key
LEFT JOIN core.agg_sales sa
  ON sa.date_key = bg.date_key
 AND sa.store_key = bg.store_key
 AND sa.sku_key = bg.sku_key
LEFT JOIN core.agg_writeoffs w
  ON w.date_key = bg.date_key
 AND w.store_key = bg.store_key
 AND w.sku_key = bg.sku_key;