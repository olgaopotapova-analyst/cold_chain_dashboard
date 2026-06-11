import io
import duckdb
import pandas as pd

from app.settings import DB_PATH


def get_connection():
    return duckdb.connect(str(DB_PATH), read_only=True)


def _sql_list(values):
    if not values:
        return None
    escaped = [str(v).replace("'", "''") for v in values if v is not None]
    if not escaped:
        return None
    return "(" + ", ".join(f"'{v}'" for v in escaped) + ")"


def _build_where(filters: dict | None):
    filters = filters or {}
    clauses = ["1=1"]

    if filters.get("start_date"):
        clauses.append(f"full_date >= DATE '{filters['start_date']}'")

    if filters.get("end_date"):
        clauses.append(f"full_date <= DATE '{filters['end_date']}'")

    regions_sql = _sql_list(filters.get("regions"))
    if regions_sql:
        clauses.append(f"region_name IN {regions_sql}")

    stores_sql = _sql_list(filters.get("stores"))
    if stores_sql:
        clauses.append(f"store_name IN {stores_sql}")

    vendors_sql = _sql_list(filters.get("vendors"))
    if vendors_sql:
        clauses.append(f"vendor_name IN {vendors_sql}")

    groups_sql = _sql_list(filters.get("groups"))
    if groups_sql:
        clauses.append(f"group_name IN {groups_sql}")

    subgroups_sql = _sql_list(filters.get("subgroups"))
    if subgroups_sql:
        clauses.append(f"subgroup_name IN {subgroups_sql}")
    
    skus_sql = _sql_list(filters.get("skus"))
    if skus_sql:
        clauses.append(f"sku_name IN {skus_sql}")

    if filters.get("is_withdrawn") is not None:
        val = "TRUE" if filters["is_withdrawn"] else "FALSE"
        clauses.append(f"is_withdrawn = {val}")

    return " AND ".join(clauses)

def _build_store_where(filters: dict | None):
    filters = filters or {}
    clauses = ["1=1"]

    if filters.get("start_date"):
        clauses.append(f"full_date >= DATE '{filters['start_date']}'")

    if filters.get("end_date"):
        clauses.append(f"full_date <= DATE '{filters['end_date']}'")

    stores_sql = _sql_list(filters.get("stores"))
    if stores_sql:
        clauses.append(f"store_name IN {stores_sql}")

    return " AND ".join(clauses)


def get_overview_filter_options(filters: dict | None):
    con = get_connection()
    where_sql = _build_where(filters)

    date_df = con.execute(f"""
        SELECT MIN(full_date) AS min_date, MAX(full_date) AS max_date
        FROM sem.mart_overview_daily
        WHERE {where_sql}
    """).fetchdf()

    regions_df = con.execute(f"""
        SELECT DISTINCT region_name
        FROM sem.mart_overview_daily
        WHERE {where_sql} AND region_name IS NOT NULL
        ORDER BY region_name
    """).fetchdf()

    stores_df = con.execute(f"""
        SELECT DISTINCT store_name
        FROM sem.mart_overview_daily
        WHERE {where_sql} AND store_name IS NOT NULL
        ORDER BY store_name
    """).fetchdf()

    vendors_df = con.execute(f"""
        SELECT DISTINCT vendor_name
        FROM sem.mart_overview_daily
        WHERE {where_sql} AND vendor_name IS NOT NULL
        ORDER BY vendor_name
    """).fetchdf()

    groups_df = con.execute(f"""
        SELECT DISTINCT group_name
        FROM sem.mart_overview_daily
        WHERE {where_sql} AND group_name IS NOT NULL
        ORDER BY group_name
    """).fetchdf()

    subgroups_df = con.execute(f"""
        SELECT DISTINCT subgroup_name
        FROM sem.mart_overview_daily
        WHERE {where_sql} AND subgroup_name IS NOT NULL
        ORDER BY subgroup_name
    """).fetchdf()

    skus_df = con.execute(f"""
        SELECT DISTINCT sku_name
        FROM sem.mart_overview_daily
        WHERE {where_sql} AND sku_name IS NOT NULL
        ORDER BY sku_name
    """).fetchdf()

    return {
        "min_date": None if date_df.empty else date_df.iloc[0]["min_date"],
        "max_date": None if date_df.empty else date_df.iloc[0]["max_date"],
        "regions": regions_df["region_name"].dropna().tolist() if not regions_df.empty else [],
        "stores": stores_df["store_name"].dropna().tolist() if not stores_df.empty else [],
        "vendors": vendors_df["vendor_name"].dropna().tolist() if not vendors_df.empty else [],
        "groups": groups_df["group_name"].dropna().tolist() if not groups_df.empty else [],
        "subgroups": subgroups_df["subgroup_name"].dropna().tolist() if not subgroups_df.empty else [],
        "skus": skus_df["sku_name"].dropna().tolist() if not skus_df.empty else [],
    }


def get_overview_kpis(filters: dict | None):
    con = get_connection()
    where_sql = _build_where(filters)

    df = con.execute(f"""
        SELECT
            COALESCE(SUM(claims_cnt), 0) AS claims_cnt,
            COALESCE(SUM(sales_qty), 0) AS sales_qty,
            COALESCE(SUM(revenue_amount_vat), 0) AS revenue_amount_vat,
            COALESCE(SUM(margin_amount_vat), 0) AS margin_amount_vat,
            COALESCE(SUM(writeoff_expiry_qty), 0) AS writeoff_expiry_qty,
            COALESCE(SUM(writeoff_expiry_cost_vat), 0) AS writeoff_expiry_cost_vat,
            COALESCE(SUM(writeoff_quality_qty), 0) AS writeoff_quality_qty,
            COALESCE(SUM(writeoff_quality_cost_vat), 0) AS writeoff_quality_cost_vat,
            COALESCE(SUM(writeoff_total_qty), 0) AS writeoff_total_qty,
            COALESCE(SUM(writeoff_total_cost_vat), 0) AS writeoff_total_cost_vat,
            COALESCE(SUM(zc_sales_qty_total), 0) AS zc_sales_qty,
            COALESCE(SUM(zc_sales_amount_total), 0) AS zc_sales_amount,
            CASE
                WHEN COALESCE(SUM(sales_qty), 0) = 0 THEN 0
                ELSE COALESCE(SUM(claims_cnt), 0) * 10000.0 / SUM(sales_qty)
            END AS claims_per_10k_sales
        FROM sem.mart_overview_daily
        WHERE {where_sql}
    """).fetchdf()

    return df.iloc[0].to_dict()


def get_overview_trend(filters: dict | None, grain="day"):
    con = get_connection()
    where_sql = _build_where(filters)

    if grain == "week":
        period_expr = "date_trunc('week', full_date)"
    elif grain == "month":
        period_expr = "date_trunc('month', full_date)"
    else:
        period_expr = "full_date"

    return con.execute(f"""
        SELECT
            {period_expr} AS period,
            SUM(claims_cnt) AS claims_cnt,
            CASE
                WHEN SUM(sales_qty) = 0 THEN 0
                ELSE SUM(claims_cnt) * 10000.0 / SUM(sales_qty)
            END AS claims_per_10k_sales
        FROM sem.mart_overview_daily
        WHERE {where_sql}
        GROUP BY 1
        ORDER BY 1
    """).fetchdf()

def get_top_dimension(filters: dict | None, dimension: str, limit: int = 10):
    con = get_connection()
    where_sql = _build_where(filters)

    allowed = {"group_name", "subgroup_name", "vendor_name", "sku_name"}
    if dimension not in allowed:
        return pd.DataFrame(columns=["bucket", "claims_cnt"])

    return con.execute(f"""
        SELECT
            {dimension} AS bucket,
            SUM(claims_cnt) AS claims_cnt
        FROM sem.mart_overview_daily
        WHERE {where_sql} AND {dimension} IS NOT NULL
        GROUP BY 1
        ORDER BY 2 DESC, 1
        LIMIT {int(limit)}
    """).fetchdf()


def get_top_stores(filters: dict, bucket: str, rank_metric: str = "claims_cnt", limit: int = 30) -> pd.DataFrame:
    where_sql = _build_where(filters)
    con = get_connection()

    rank_expr = "claims_cnt"
    if rank_metric == "claims_per_10k_sales":
        rank_expr = "claims_per_10k_sales"

    sql = f"""
        WITH store_agg AS (
            SELECT
                store_name,
                SUM(claims_cnt) AS claims_cnt,
                SUM(sales_qty) AS sales_qty,
                SUM(revenue_amount_vat) AS revenue_amount_vat,
                CASE
                    WHEN COALESCE(SUM(sales_qty), 0) = 0 THEN 0
                    ELSE SUM(claims_cnt) * 10000.0 / SUM(sales_qty)
                END AS claims_per_10k_sales
            FROM sem.mart_overview_daily
            WHERE {where_sql}
              AND bucket_ds_vs = '{bucket}'
            GROUP BY store_name
        )
        SELECT
            store_name AS "ТТ",
            CAST(ROUND(claims_cnt, 0) AS BIGINT) AS "Обращения",
            ROUND(claims_per_10k_sales, 2) AS "Обращения на 10к продаж",
            CAST(ROUND(sales_qty, 0) AS BIGINT) AS "Продажи, шт",
            CAST(ROUND(revenue_amount_vat, 0) AS BIGINT) AS "Выручка"
        FROM store_agg
        ORDER BY {rank_expr} DESC, claims_cnt DESC, store_name ASC
        LIMIT {int(limit)}
    """
    return con.execute(sql).fetchdf()


def export_overview_detail_xlsx(filters: dict | None):
    con = get_connection()
    where_sql = _build_where(filters)

    df = con.execute(f"""
        SELECT
            full_date,
            store_name,
            format_name,
            region_name,
            vendor_name,
            group_name,
            subgroup_name,
            sku_name,
            sku_id,
            is_withdrawn,
            sales_qty,
            revenue_amount_vat,
            margin_amount_vat,
            writeoff_expiry_qty,
            writeoff_quality_qty,
            writeoff_total_qty,
            writeoff_expiry_cost_vat,
            writeoff_quality_cost_vat,
            writeoff_total_cost_vat,
            zc_sales_qty_total,
            zc_sales_amount_total,
            claims_cnt,
            claim_qty,
            claims_per_10k_sales
        FROM sem.mart_overview_daily
        WHERE {where_sql}
        ORDER BY full_date, store_name, sku_name
    """).fetchdf()

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        df.to_excel(writer, index=False, sheet_name="overview")
    output.seek(0)
    return output.read()
def get_claims_mix_by_bucket(filters: dict) -> pd.DataFrame:
    where_sql = _build_where(filters)
    con = get_connection()

    sql = f"""
        SELECT
            bucket_ds_vs AS bucket,
            SUM(claims_cnt) AS claims_cnt
        FROM sem.mart_overview_daily
        WHERE {where_sql}
          AND bucket_ds_vs IS NOT NULL
        GROUP BY 1
        ORDER BY claims_cnt DESC
    """
    return con.execute(sql).fetchdf()


def get_claims_mix_vs_subformats(filters: dict) -> pd.DataFrame:
    where_sql = _build_where(filters)
    con = get_connection()

    sql = f"""
        SELECT
            COALESCE(format_name, 'Не указан') AS bucket,
            SUM(claims_cnt) AS claims_cnt
        FROM sem.mart_overview_daily
        WHERE {where_sql}
          AND bucket_ds_vs = 'ВС'
        GROUP BY 1
        ORDER BY claims_cnt DESC, 1
    """
    return con.execute(sql).fetchdf()