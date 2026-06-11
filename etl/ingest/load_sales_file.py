from pathlib import Path
import pandas as pd
import duckdb

from app.settings import RAW_SALES_DIR, DB_PATH


COLUMN_MAP = {
    "name_TT": "store_name",
    "Формат": "format_name",
    "Регион": "region_name",
    "ГруппаТов": "group_name",
    "Подгруппа": "subgroup_name",
    "Товар": "sku_name",
    "id_tov": "sku_id",
    "Выведена": "is_withdrawn",
    "Период": "event_date",
    "_|Продажи+ЮЛ_Колво": "sales_qty",
    "_|Продажи+ЮЛ_Сумма": "sales_amount_vat",
    "_|Продажи+ЮЛ_Сумма без НДС": "sales_amount_no_vat",
    "_|Списания_Срок колво": "writeoff_expiry_qty",
    "_|Продажи+ЮЛ_Маржа c НДС": "margin_amount_vat",
    "_|Продажи+ЮЛ_Маржа без НДС": "margin_amount_no_vat",
    "_|Списания_Кач колво": "writeoff_quality_qty",
    "_|Списания_Срок сумма по с/с с НДС": "writeoff_expiry_cost_vat",
    "_|Списания_Кач сумма по с/с с НДС": "writeoff_quality_cost_vat",
    "_|Списания_Срок сумма по с/с без НДС": "writeoff_expiry_cost_no_vat",
    "_|Списания_Кач сумма по с/с без НДС": "writeoff_quality_cost_no_vat",
    "_|Продажи_ЗЦ колво онлайн": "zc_sales_qty_online",
    "_|Продажи_ЗЦ колво оффлайн": "zc_sales_qty_offline",
    "_|Продажи_ЗЦ сумма оффлайн": "zc_sales_amount_offline",
    "_|Продажи_ЗЦ сумма онлайн": "zc_sales_amount_online",
    "_|Прочее_Потери по ЗЦ": "zc_loss_amount",
}


NUMERIC_COLUMNS = [
    "sku_id",
    "sales_qty",
    "sales_amount_vat",
    "sales_amount_no_vat",
    "writeoff_expiry_qty",
    "margin_amount_vat",
    "margin_amount_no_vat",
    "writeoff_quality_qty",
    "writeoff_expiry_cost_vat",
    "writeoff_quality_cost_vat",
    "writeoff_expiry_cost_no_vat",
    "writeoff_quality_cost_no_vat",
    "zc_sales_qty_online",
    "zc_sales_qty_offline",
    "zc_sales_amount_offline",
    "zc_sales_amount_online",
    "zc_loss_amount",
]


def normalize_sales_df(df: pd.DataFrame, source_file_name: str) -> pd.DataFrame:
    df = df.rename(columns=COLUMN_MAP).copy()

    required_cols = list(COLUMN_MAP.values())
    for col in required_cols:
        if col not in df.columns:
            df[col] = None

    df = df[required_cols]

    for col in ["store_name", "format_name", "region_name", "group_name", "subgroup_name", "sku_name"]:
        df[col] = df[col].astype(str).str.strip()

    df["is_withdrawn"] = (
        df["is_withdrawn"]
        .astype(str)
        .str.strip()
        .str.lower()
        .map({"да": True, "нет": False})
    )

    df["event_date"] = pd.to_datetime(df["event_date"].astype(str).str.strip(), format="%Y.%m.%d", errors="coerce")

    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    df["source_file_name"] = source_file_name
    df["load_ts"] = pd.Timestamp.now()

    df["zc_sales_qty_total"] = df["zc_sales_qty_online"] + df["zc_sales_qty_offline"]
    df["zc_sales_amount_total"] = df["zc_sales_amount_online"] + df["zc_sales_amount_offline"]
    df["writeoff_total_qty"] = df["writeoff_expiry_qty"] + df["writeoff_quality_qty"]
    df["writeoff_total_cost_vat"] = df["writeoff_expiry_cost_vat"] + df["writeoff_quality_cost_vat"]
    df["sales_channel_qty_total"] = df["sales_qty"]

    return df


def ensure_schema(con: duckdb.DuckDBPyConnection):
    con.execute("CREATE SCHEMA IF NOT EXISTS stg")
    con.execute("""
        CREATE TABLE IF NOT EXISTS stg.sales_raw (
            store_name VARCHAR,
            format_name VARCHAR,
            region_name VARCHAR,
            group_name VARCHAR,
            subgroup_name VARCHAR,
            sku_name VARCHAR,
            sku_id BIGINT,
            is_withdrawn BOOLEAN,
            event_date DATE,
            sales_qty DOUBLE,
            sales_amount_vat DOUBLE,
            sales_amount_no_vat DOUBLE,
            writeoff_expiry_qty DOUBLE,
            margin_amount_vat DOUBLE,
            margin_amount_no_vat DOUBLE,
            writeoff_quality_qty DOUBLE,
            writeoff_expiry_cost_vat DOUBLE,
            writeoff_quality_cost_vat DOUBLE,
            writeoff_expiry_cost_no_vat DOUBLE,
            writeoff_quality_cost_no_vat DOUBLE,
            zc_sales_qty_online DOUBLE,
            zc_sales_qty_offline DOUBLE,
            zc_sales_amount_offline DOUBLE,
            zc_sales_amount_online DOUBLE,
            zc_loss_amount DOUBLE,
            source_file_name VARCHAR,
            load_ts TIMESTAMP,
            zc_sales_qty_total DOUBLE,
            zc_sales_amount_total DOUBLE,
            writeoff_total_qty DOUBLE,
            writeoff_total_cost_vat DOUBLE,
            sales_channel_qty_total DOUBLE
        )
    """)


def load_sales_files():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    RAW_SALES_DIR.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(str(DB_PATH))
    ensure_schema(con)

    files = sorted(RAW_SALES_DIR.glob("*.xlsx"))
    if not files:
        print("No XLSX files found in", RAW_SALES_DIR)
        return

    for file_path in files:
        df = pd.read_excel(file_path, sheet_name="Лист1")
        df = normalize_sales_df(df, file_path.name)

        con.register("sales_df", df)
        con.execute("""
            INSERT INTO stg.sales_raw
            SELECT * FROM sales_df
        """)
        con.unregister("sales_df")

        print(f"Loaded {file_path.name}: {len(df)} rows")


if __name__ == "__main__":
    load_sales_files()