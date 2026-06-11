CREATE SCHEMA IF NOT EXISTS sem;

CREATE OR REPLACE VIEW sem.dim_store AS
SELECT DISTINCT
    TRIM(store_code) AS store_code,
    NULLIF(TRIM(store_name), '') AS store_name,
    NULLIF(TRIM(store_format_raw), '') AS store_format_raw,
    NULLIF(TRIM(region_name), '') AS region_name,
    CASE
        WHEN lower(trim(store_format_raw)) = 'даркстор' THEN 'ДС'
        WHEN lower(trim(store_format_raw)) IN ('вайтстор', 'шмель', 'жук', 'грейстор', 'избенка') THEN 'ВС'
        ELSE NULL
    END AS bucket_ds_vs
FROM stg.store_ref_raw;