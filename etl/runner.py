from pathlib import Path
from app.services.duckdb_client import get_connection
from etl.ingest.xlsx_loader import load_claims_xlsx
from etl.staging.normalize_columns import normalize_claims_df
from etl.core.facts_claims import build_claims_fact

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "storage" / "raw"
CLAIMS_FILE = RAW_DIR / "Obrashcheniia_Primer.xlsx"

def ensure_schema_and_tables(con):
    con.execute("CREATE SCHEMA IF NOT EXISTS stg")
    con.execute("CREATE SCHEMA IF NOT EXISTS core")
    con.execute("CREATE SCHEMA IF NOT EXISTS sem")

    con.execute("""
        CREATE TABLE IF NOT EXISTS stg.claims_raw (
            source_file_name VARCHAR,
            sheet_name VARCHAR,
            row_num BIGINT,
            sku_name_raw VARCHAR,
            vendor_name_raw VARCHAR,
            store_raw VARCHAR,
            qty_raw VARCHAR,
            uom_raw VARCHAR,
            claim_type_code_raw VARCHAR,
            claim_reason_raw VARCHAR,
            claim_number_raw VARCHAR,
            claim_date_raw VARCHAR,
            technologist_name_raw VARCHAR,
            inspection_value_raw VARCHAR,
            loaded_at TIMESTAMP DEFAULT current_timestamp
        )
    """)

    con.execute("""
        CREATE TABLE IF NOT EXISTS core.fact_claims (
            claim_number VARCHAR,
            claim_date DATE,
            sku_name_raw VARCHAR,
            vendor_name_raw VARCHAR,
            store_raw VARCHAR,
            store_code_raw VARCHAR,
            store_name_raw VARCHAR,
            qty DOUBLE,
            uom VARCHAR,
            claim_type_code VARCHAR,
            claim_reason VARCHAR,
            technologist_name VARCHAR,
            inspection_value VARCHAR,
            source_file_name VARCHAR,
            sheet_name VARCHAR,
            row_num BIGINT,
            loaded_at TIMESTAMP DEFAULT current_timestamp
        )
    """)

    con.execute("""
        CREATE OR REPLACE VIEW sem.mart_claims_daily AS
        SELECT
            claim_date,
            claim_reason,
            claim_type_code,
            vendor_name_raw,
            store_code_raw,
            store_name_raw,
            COUNT(*) AS claims_cnt,
            SUM(COALESCE(qty, 0)) AS qty_sum
        FROM core.fact_claims
        GROUP BY 1,2,3,4,5,6
    """)

def run():
    if not CLAIMS_FILE.exists():
        raise FileNotFoundError(f"Файл не найден: {CLAIMS_FILE}")

    con = get_connection()
    ensure_schema_and_tables(con)

    con.execute("DELETE FROM stg.claims_raw")
    con.execute("DELETE FROM core.fact_claims")

    sheet_name, raw_df = load_claims_xlsx(CLAIMS_FILE)
    stg_df = normalize_claims_df(raw_df)
    stg_df["source_file_name"] = CLAIMS_FILE.name
    stg_df["sheet_name"] = sheet_name
    stg_df["row_num"] = range(1, len(stg_df) + 1)

    stg_insert = stg_df[
        [
            "source_file_name",
            "sheet_name",
            "row_num",
            "sku_name_raw",
            "vendor_name_raw",
            "store_raw",
            "qty_raw",
            "uom_raw",
            "claim_type_code_raw",
            "claim_reason_raw",
            "claim_number_raw",
            "claim_date_raw",
            "technologist_name_raw",
            "inspection_value_raw",
        ]
    ].copy()

    fact_df = build_claims_fact(stg_df, CLAIMS_FILE.name, sheet_name)

    con.register("stg_claims_df", stg_insert)
    con.execute("INSERT INTO stg.claims_raw BY NAME SELECT * FROM stg_claims_df")
    con.unregister("stg_claims_df")

    con.register("fact_claims_df", fact_df)
    con.execute("INSERT INTO core.fact_claims BY NAME SELECT * FROM fact_claims_df")
    con.unregister("fact_claims_df")

    result = con.execute("""
        SELECT claim_date, claim_type_code, COUNT(*) AS claims_cnt
        FROM core.fact_claims
        GROUP BY 1, 2
        ORDER BY 1, 2
        LIMIT 20
    """).fetchdf()

    print(result)
    con.close()

if __name__ == "__main__":
    run()