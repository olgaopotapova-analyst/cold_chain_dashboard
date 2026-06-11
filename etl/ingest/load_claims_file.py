from pathlib import Path
import pandas as pd
import duckdb

from app.settings import STORAGE_DIR, DB_PATH

RAW_CLAIMS_DIR = STORAGE_DIR / "raw" / "claims"

COLUMN_MAP = {
    "Номенклатура": "sku_name",
    "Производитель": "vendor_name",
    "ТТ": "store_name",
    "Кол-во": "claim_qty",
    "Ед. изм": "unit_name",
    "Тип жалобы": "claim_type",
    "№ обращения": "claim_number",
    "Дата обращения": "claim_date",
    "Технолог": "technologist_name",
    "Проверка": "inspection_result",
}

TARGET_COLUMNS = [
    "sku_name",
    "vendor_name",
    "store_name",
    "claim_qty",
    "unit_name",
    "claim_type",
    "claim_number",
    "claim_date",
    "technologist_name",
    "inspection_result",
    "source_file_name",
    "load_ts",
    "claims_cnt",
    "store_format_bucket",
    "store_code",
]


def normalize_claims_df(df: pd.DataFrame, source_file_name: str) -> pd.DataFrame:
    df = df.rename(columns=COLUMN_MAP).copy()

    for col in COLUMN_MAP.values():
        if col not in df.columns:
            df[col] = None

    df = df[list(COLUMN_MAP.values())]

    text_cols = [
        "sku_name",
        "vendor_name",
        "store_name",
        "unit_name",
        "claim_type",
        "technologist_name",
        "inspection_result",
    ]
    for col in text_cols:
        df[col] = df[col].astype(str).str.strip()
        df[col] = df[col].replace({"": None, "nan": None, "None": None})

    df["claim_qty"] = pd.to_numeric(df["claim_qty"], errors="coerce").fillna(0)
    df["claim_number"] = pd.to_numeric(df["claim_number"], errors="coerce")
    df["claim_date"] = pd.to_datetime(df["claim_date"], errors="coerce")

    df["source_file_name"] = source_file_name
    df["load_ts"] = pd.Timestamp.now()
    df["claims_cnt"] = 1

    df["store_format_bucket"] = df["store_name"].fillna("").str.extract(r"^\d+([А-ЯA-Z]+)_", expand=False)
    df["store_code"] = df["store_name"].fillna("").str.extract(r"^(\d+)", expand=False)

    df = df[TARGET_COLUMNS]

    return df


def ensure_schema(con: duckdb.DuckDBPyConnection):
    con.execute("CREATE SCHEMA IF NOT EXISTS stg")
    con.execute("""
        CREATE TABLE IF NOT EXISTS stg.claims_raw (
            sku_name VARCHAR,
            vendor_name VARCHAR,
            store_name VARCHAR,
            claim_qty DOUBLE,
            unit_name VARCHAR,
            claim_type VARCHAR,
            claim_number BIGINT,
            claim_date TIMESTAMP,
            technologist_name VARCHAR,
            inspection_result VARCHAR,
            source_file_name VARCHAR,
            load_ts TIMESTAMP,
            claims_cnt INTEGER,
            store_format_bucket VARCHAR,
            store_code VARCHAR
        )
    """)


def load_claims_files():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    RAW_CLAIMS_DIR.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(str(DB_PATH))
    ensure_schema(con)

    files = sorted(RAW_CLAIMS_DIR.glob("*.xlsx"))
    if not files:
        print("No XLSX files found in", RAW_CLAIMS_DIR)
        return

    for file_path in files:
        df = pd.read_excel(file_path, sheet_name="Sheet1")
        df = normalize_claims_df(df, file_path.name)

        con.register("claims_df", df)
        con.execute("""
            INSERT INTO stg.claims_raw (
                sku_name,
                vendor_name,
                store_name,
                claim_qty,
                unit_name,
                claim_type,
                claim_number,
                claim_date,
                technologist_name,
                inspection_result,
                source_file_name,
                load_ts,
                claims_cnt,
                store_format_bucket,
                store_code
            )
            SELECT
                sku_name,
                vendor_name,
                store_name,
                claim_qty,
                unit_name,
                claim_type,
                claim_number,
                claim_date,
                technologist_name,
                inspection_result,
                source_file_name,
                load_ts,
                claims_cnt,
                store_format_bucket,
                store_code
            FROM claims_df
        """)
        con.unregister("claims_df")

        print(f"Loaded {file_path.name}: {len(df)} rows")


if __name__ == "__main__":
    load_claims_files()