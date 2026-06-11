import pandas as pd

def split_store(store_raw: str):
    if not isinstance(store_raw, str) or not store_raw.strip():
        return None, None

    value = store_raw.strip()
    if "_" in value:
        left, right = value.split("_", 1)
        return left.strip(), right.strip()
    return value, value

def build_claims_fact(df: pd.DataFrame, source_file_name: str, sheet_name: str) -> pd.DataFrame:
    fact = df.copy()

    fact["row_num"] = range(1, len(fact) + 1)
    fact["source_file_name"] = source_file_name
    fact["sheet_name"] = sheet_name

    fact["qty"] = pd.to_numeric(fact["qty_raw"], errors="coerce")
    fact["claim_date"] = pd.to_datetime(fact["claim_date_raw"], errors="coerce")
    fact["claim_number"] = fact["claim_number_raw"].astype(str).str.strip()

    parsed = fact["store_raw"].apply(split_store)
    fact["store_code_raw"] = parsed.apply(lambda x: x[0] if x else None)
    fact["store_name_raw"] = parsed.apply(lambda x: x[1] if x else None)

    fact["uom"] = fact["uom_raw"]
    fact["claim_type_code"] = fact["claim_type_code_raw"]
    fact["claim_reason"] = fact["claim_reason_raw"]

    fact["inspection_value"] = fact["inspection_value_raw"].astype(str).replace({"nan": None})
    fact["technologist_name"] = fact["technologist_name_raw"]

    return fact[
        [
            "claim_number",
            "claim_date",
            "sku_name_raw",
            "vendor_name_raw",
            "store_raw",
            "store_code_raw",
            "store_name_raw",
            "qty",
            "uom",
            "claim_type_code",
            "claim_reason",
            "technologist_name",
            "inspection_value",
            "source_file_name",
            "sheet_name",
            "row_num",
        ]
    ].copy()