# app/services/audit_service.py
from app.services.duckdb_client import get_connection

def get_last_refresh_ts():
    con = get_connection(read_only=True)
    try:
        df = con.execute("""
            SELECT MAX(last_refresh_ts) AS last_refresh_ts
            FROM (
                SELECT MAX(load_ts) AS last_refresh_ts FROM stg.claims_raw
                UNION ALL
                SELECT MAX(load_ts) AS last_refresh_ts FROM stg.sales_raw
                UNION ALL
                SELECT MAX(load_ts) AS last_refresh_ts FROM stg.store_ref_raw
            ) t
        """).fetchdf()

        if df.empty or df.iloc[0]["last_refresh_ts"] is None:
            return "Нет данных"

        return str(df.iloc[0]["last_refresh_ts"])
    finally:
        con.close()