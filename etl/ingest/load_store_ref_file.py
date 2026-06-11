from pathlib import Path
import duckdb
import pandas as pd

DB_PATH = "storage/db/analytics.duckdb"
FILE_PATH = "storage/raw/spravochnik/Spravochnik_TT.xlsx"


def main():
    con = duckdb.connect(DB_PATH)

    con.execute("""
        CREATE SCHEMA IF NOT EXISTS stg;
    """)

    con.execute("""
        CREATE TABLE IF NOT EXISTS stg.store_ref_raw (
            store_code VARCHAR,
            store_name VARCHAR,
            store_format_raw VARCHAR,
            region_name VARCHAR,
            source_file_name VARCHAR,
            load_ts TIMESTAMP
        );
    """)

    existing_cols = set(
        con.execute("DESCRIBE stg.store_ref_raw").fetchdf()["column_name"].tolist()
    )
    if "region_name" not in existing_cols:
        con.execute("ALTER TABLE stg.store_ref_raw ADD COLUMN region_name VARCHAR")

    df = pd.read_excel(FILE_PATH)

    rename_map = {
        "n": "store_code",
        "name_TT": "store_name",
        "Формат": "store_format_raw",
        "region_tt": "region_name",
    }
    df = df.rename(columns=rename_map)

    keep_cols = ["store_code", "store_name", "store_format_raw", "region_name"]
    df = df[keep_cols].copy()

    for col in keep_cols:
        df[col] = df[col].fillna("").astype(str).str.strip()

    df["source_file_name"] = Path(FILE_PATH).name

    con.execute("DELETE FROM stg.store_ref_raw WHERE source_file_name = ?", [Path(FILE_PATH).name])
    con.register("store_ref_df", df)

    con.execute("""
        INSERT INTO stg.store_ref_raw (
            store_code,
            store_name,
            store_format_raw,
            region_name,
            source_file_name,
            load_ts
        )
        SELECT
            store_code,
            store_name,
            store_format_raw,
            region_name,
            source_file_name,
            now() AS load_ts
        FROM store_ref_df
    """)

    print(f"Loaded {Path(FILE_PATH).name}: {len(df)} rows")


if __name__ == "__main__":
    main()