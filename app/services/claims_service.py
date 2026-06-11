from app.services.duckdb_client import get_connection


def _normalize_list(value):
    if not value:
        return []
    if isinstance(value, list):
        return [x for x in value if x not in (None, "", [])]
    return [value]


def build_where_clause(
    date_from=None,
    date_to=None,
    stores=None,
    vendors=None,
    claim_types=None,
    claim_reasons=None,
    clicked_date=None,
):
    stores = _normalize_list(stores)
    vendors = _normalize_list(vendors)
    claim_types = _normalize_list(claim_types)
    claim_reasons = _normalize_list(claim_reasons)

    clauses = ["1=1"]
    params = []

    if date_from:
        clauses.append("claim_date >= ?")
        params.append(date_from)

    if date_to:
        clauses.append("claim_date <= ?")
        params.append(date_to)

    if stores:
        placeholders = ",".join(["?"] * len(stores))
        clauses.append(f"store_code_raw IN ({placeholders})")
        params.extend(stores)

    if vendors:
        placeholders = ",".join(["?"] * len(vendors))
        clauses.append(f"vendor_name_raw IN ({placeholders})")
        params.extend(vendors)

    if claim_types:
        placeholders = ",".join(["?"] * len(claim_types))
        clauses.append(f"claim_type_code IN ({placeholders})")
        params.extend(claim_types)

    if claim_reasons:
        placeholders = ",".join(["?"] * len(claim_reasons))
        clauses.append(f"COALESCE(claim_reason, 'Не указано') IN ({placeholders})")
        params.extend(claim_reasons)

    if clicked_date:
        clauses.append("claim_date = ?")
        params.append(clicked_date)

    return " AND ".join(clauses), params


def get_filter_options_filtered(date_from=None, date_to=None, stores=None, vendors=None, claim_types=None):
    con = get_connection(read_only=False)
    where_sql, params = build_where_clause(date_from, date_to, stores, vendors, claim_types)

    stores_df = con.execute(f"""
        SELECT DISTINCT store_code_raw
        FROM core.fact_claims
        WHERE {where_sql}
          AND store_code_raw IS NOT NULL
        ORDER BY store_code_raw
    """, params).fetchdf()

    vendors_df = con.execute(f"""
        SELECT DISTINCT vendor_name_raw
        FROM core.fact_claims
        WHERE {where_sql}
          AND vendor_name_raw IS NOT NULL
        ORDER BY vendor_name_raw
    """, params).fetchdf()

    types_df = con.execute(f"""
        SELECT DISTINCT claim_type_code
        FROM core.fact_claims
        WHERE {where_sql}
          AND claim_type_code IS NOT NULL
        ORDER BY claim_type_code
    """, params).fetchdf()

    reason_df = con.execute(f"""
        SELECT DISTINCT COALESCE(claim_reason, 'Не указано') AS claim_reason
        FROM core.fact_claims
        WHERE {where_sql}
        ORDER BY claim_reason
    """, params).fetchdf()

    dates = con.execute("""
        SELECT MIN(claim_date), MAX(claim_date)
        FROM core.fact_claims
    """).fetchone()

    con.close()

    return {
        "stores": stores_df["store_code_raw"].tolist(),
        "vendors": vendors_df["vendor_name_raw"].tolist(),
        "claim_types": types_df["claim_type_code"].tolist(),
        "claim_reasons": reason_df["claim_reason"].tolist(),
        "min_date": str(dates[0]) if dates[0] else None,
        "max_date": str(dates[1]) if dates[1] else None,
    }


def get_claims_kpis_filtered(
    date_from=None,
    date_to=None,
    stores=None,
    vendors=None,
    claim_types=None,
    claim_reasons=None,
    clicked_date=None,
):
    con = get_connection(read_only=False)
    where_sql, params = build_where_clause(
        date_from, date_to, stores, vendors, claim_types, claim_reasons, clicked_date
    )

    row = con.execute(f"""
        SELECT
            COUNT(*) AS claims_cnt,
            COUNT(DISTINCT claim_number) AS unique_claims_cnt,
            COUNT(DISTINCT store_code_raw) AS store_cnt,
            COUNT(DISTINCT sku_name_raw) AS sku_cnt,
            COUNT(DISTINCT vendor_name_raw) AS vendor_cnt,
            SUM(COALESCE(qty, 0)) AS qty_sum
        FROM core.fact_claims
        WHERE {where_sql}
    """, params).fetchone()

    con.close()

    return {
        "claims_cnt": row[0] or 0,
        "unique_claims_cnt": row[1] or 0,
        "store_cnt": row[2] or 0,
        "sku_cnt": row[3] or 0,
        "vendor_cnt": row[4] or 0,
        "qty_sum": row[5] or 0,
    }


def get_claims_daily(
    date_from=None,
    date_to=None,
    stores=None,
    vendors=None,
    claim_types=None,
    claim_reasons=None,
    clicked_date=None,
):
    con = get_connection(read_only=False)
    where_sql, params = build_where_clause(
        date_from, date_to, stores, vendors, claim_types, claim_reasons, clicked_date
    )

    df = con.execute(f"""
        SELECT
            claim_date,
            COUNT(*) AS claims_cnt
        FROM core.fact_claims
        WHERE {where_sql}
        GROUP BY claim_date
        ORDER BY claim_date
    """, params).fetchdf()

    con.close()
    return df


def get_claims_reasons(
    date_from=None,
    date_to=None,
    stores=None,
    vendors=None,
    claim_types=None,
    claim_reasons=None,
    clicked_date=None,
):
    con = get_connection(read_only=False)
    where_sql, params = build_where_clause(
        date_from, date_to, stores, vendors, claim_types, claim_reasons, clicked_date
    )

    df = con.execute(f"""
        SELECT
            COALESCE(claim_reason, 'Не указано') AS claim_reason,
            COUNT(*) AS claims_cnt
        FROM core.fact_claims
        WHERE {where_sql}
        GROUP BY 1
        ORDER BY claims_cnt DESC
        LIMIT 10
    """, params).fetchdf()

    con.close()
    return df


def get_claims_details(
    date_from=None,
    date_to=None,
    stores=None,
    vendors=None,
    claim_types=None,
    claim_reasons=None,
    clicked_date=None,
):
    con = get_connection(read_only=False)
    where_sql, params = build_where_clause(
        date_from, date_to, stores, vendors, claim_types, claim_reasons, clicked_date
    )

    df = con.execute(f"""
        SELECT
            claim_date,
            claim_number,
            sku_name_raw,
            vendor_name_raw,
            store_code_raw,
            store_name_raw,
            qty,
            uom,
            claim_type_code,
            claim_reason,
            technologist_name
        FROM core.fact_claims
        WHERE {where_sql}
        ORDER BY claim_date DESC, claim_number DESC
    """, params).fetchdf()

    con.close()
    return df


def parse_sort_by(sort_by):
    if not sort_by:
        return "claim_date DESC, claim_number DESC"

    allowed_columns = {
        "claim_date",
        "claim_number",
        "sku_name_raw",
        "vendor_name_raw",
        "store_code_raw",
        "store_name_raw",
        "qty",
        "uom",
        "claim_type_code",
        "claim_reason",
        "technologist_name",
    }

    parts = []
    for item in sort_by:
        col = item.get("column_id")
        direction = str(item.get("direction", "asc")).upper()

        if col not in allowed_columns:
            continue

        if direction not in ("ASC", "DESC"):
            direction = "ASC"

        parts.append(f"{col} {direction}")

    return ", ".join(parts) if parts else "claim_date DESC, claim_number DESC"


def split_filter_part(filter_part):
    operators = [
        [" ge ", ">="],
        [" le ", "<="],
        [" lt ", "<"],
        [" gt ", ">"],
        [" ne ", "!="],
        [" eq ", "="],
        [" contains ", "contains"],
        [" datestartswith ", "datestartswith"],
    ]

    for operator_type in operators:
        for op in operator_type:
            if op in filter_part:
                name_part, value_part = filter_part.split(op, 1)
                col_name = name_part[name_part.find("{") + 1:name_part.rfind("}")]

                value_part = value_part.strip()
                if value_part and value_part[0] == value_part[-1] and value_part[0] in ("'", '"', "`"):
                    value = value_part[1:-1].replace("\\" + value_part[0], value_part[0])
                else:
                    value = value_part

                return col_name, operator_type[0].strip(), value

    return None, None, None


def build_filter_query_clause(filter_query):
    if not filter_query:
        return "1=1", []

    filtering_expressions = [f.strip() for f in filter_query.split(" && ")]
    clauses = []
    params = []

    allowed_columns = {
        "claim_date",
        "claim_number",
        "sku_name_raw",
        "vendor_name_raw",
        "store_code_raw",
        "store_name_raw",
        "qty",
        "uom",
        "claim_type_code",
        "claim_reason",
        "technologist_name",
    }

    for filter_part in filtering_expressions:
        col_name, operator, value = split_filter_part(filter_part)

        if not col_name or col_name not in allowed_columns:
            continue

        if operator == "contains":
            clauses.append(f"CAST({col_name} AS VARCHAR) ILIKE ?")
            params.append(f"%{value}%")
        elif operator == "datestartswith":
            clauses.append(f"CAST({col_name} AS VARCHAR) LIKE ?")
            params.append(f"{value}%")
        elif operator in {"eq", "ne", "lt", "le", "gt", "ge"}:
            sql_op_map = {
                "eq": "=",
                "ne": "!=",
                "lt": "<",
                "le": "<=",
                "gt": ">",
                "ge": ">=",
            }
            clauses.append(f"{col_name} {sql_op_map[operator]} ?")
            params.append(value)

    return (" AND ".join(clauses) if clauses else "1=1"), params


def get_claims_details_page(
    page_current=0,
    page_size=20,
    sort_by=None,
    filter_query=None,
    date_from=None,
    date_to=None,
    stores=None,
    vendors=None,
    claim_types=None,
    claim_reasons=None,
    clicked_date=None,
):
    con = get_connection(read_only=False)

    base_where_sql, base_params = build_where_clause(
        date_from, date_to, stores, vendors, claim_types, claim_reasons, clicked_date
    )
    table_filter_sql, table_filter_params = build_filter_query_clause(filter_query)
    order_sql = parse_sort_by(sort_by)
    offset = page_current * page_size

    final_where_sql = f"({base_where_sql}) AND ({table_filter_sql})"
    final_params = base_params + table_filter_params

    df = con.execute(f"""
        SELECT
            claim_date,
            claim_number,
            sku_name_raw,
            vendor_name_raw,
            store_code_raw,
            store_name_raw,
            qty,
            uom,
            claim_type_code,
            claim_reason,
            technologist_name
        FROM core.fact_claims
        WHERE {final_where_sql}
        ORDER BY {order_sql}
        LIMIT ? OFFSET ?
    """, final_params + [page_size, offset]).fetchdf()

    total_rows = con.execute(f"""
        SELECT COUNT(*)
        FROM core.fact_claims
        WHERE {final_where_sql}
    """, final_params).fetchone()[0]

    con.close()
    return df, total_rows