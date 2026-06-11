import pandas as pd

COLUMN_MAP = {
    "Номенклатура": "sku_name_raw",
    "Производитель": "vendor_name_raw",
    "ТТ": "store_raw",
    "Кол-во": "qty_raw",
    "Ед. изм": "uom_raw",
    "Тип жалобы": "claim_type_code_raw",
    "Жалоба": "claim_reason_raw",
    "Причина": "claim_reason_raw",
    "№ обращения": "claim_number_raw",
    "Дата обращения": "claim_date_raw",
    "Технолог": "technologist_name_raw",
    "Проверка": "inspection_value_raw",
}

def normalize_claims_df(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns={c: c.strip() if isinstance(c, str) else c for c in df.columns})

    if "claim_reason_raw" not in df.columns:
        if "Тип жалобы" in df.columns and "claim_reason_raw" not in df.columns:
            pass

    df = df.rename(columns=COLUMN_MAP)

    required_cols = [
        "sku_name_raw",
        "vendor_name_raw",
        "store_raw",
        "claim_type_code_raw",
        "claim_number_raw",
        "claim_date_raw",
        "technologist_name_raw",
    ]

    for col in required_cols:
        if col not in df.columns:
            df[col] = None

    optional_cols = [
        "qty_raw",
        "uom_raw",
        "claim_reason_raw",
        "inspection_value_raw",
    ]

    for col in optional_cols:
        if col not in df.columns:
            df[col] = None

    result_cols = required_cols + optional_cols
    df = df[result_cols].copy()

    df = df[df["claim_number_raw"].notna()].copy()
    df["claim_number_raw"] = df["claim_number_raw"].astype(str).str.strip()
    df["sku_name_raw"] = df["sku_name_raw"].astype(str).str.strip()
    df["vendor_name_raw"] = df["vendor_name_raw"].astype(str).str.strip()
    df["store_raw"] = df["store_raw"].astype(str).str.strip()
    df["claim_type_code_raw"] = df["claim_type_code_raw"].astype(str).str.strip()
    df["technologist_name_raw"] = df["technologist_name_raw"].astype(str).str.strip()

    return df.reset_index(drop=True)