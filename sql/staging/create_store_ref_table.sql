CREATE SCHEMA IF NOT EXISTS stg;

CREATE TABLE IF NOT EXISTS stg.store_ref_raw (
    store_code VARCHAR,
    store_name VARCHAR,
    store_format_raw VARCHAR,
    source_file_name VARCHAR,
    load_ts TIMESTAMP
);