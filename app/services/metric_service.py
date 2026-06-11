from app.services.duckdb_client import get_connection

def get_claims_kpis():
    con = get_connection(read_only=False)

    row = con.execute("""
        SELECT
            COUNT(*) AS claims_cnt,
            COUNT(DISTINCT claim_number) AS unique_claims_cnt,
            COUNT(DISTINCT store_code_raw) AS store_cnt,
            COUNT(DISTINCT sku_name_raw) AS sku_cnt,
            COUNT(DISTINCT vendor_name_raw) AS vendor_cnt,
            SUM(COALESCE(qty, 0)) AS qty_sum
        FROM core.fact_claims
    """).fetchone()

    con.close()

    return {
        "claims_cnt": row[0] or 0,
        "unique_claims_cnt": row[1] or 0,
        "store_cnt": row[2] or 0,
        "sku_cnt": row[3] or 0,
        "vendor_cnt": row[4] or 0,
        "qty_sum": row[5] or 0,
    }