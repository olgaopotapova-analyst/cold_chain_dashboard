from urllib.parse import urlencode, parse_qs

LIST_KEYS = {"stores", "vendors", "claim_types", "claim_reasons"}

def encode_filter_state_to_query(state: dict) -> str:
    params = {}

    for key, value in (state or {}).items():
        if value in (None, "", [], {}):
            continue

        if key in LIST_KEYS and isinstance(value, list):
            if value:
                params[key] = ",".join(str(x) for x in value)
        else:
            params[key] = str(value)

    query = urlencode(params)
    return f"?{query}" if query else ""

def decode_query_to_filter_state(search: str) -> dict:
    if not search:
        return {}

    raw = parse_qs(search.lstrip("?"), keep_blank_values=False)
    result = {}

    for key, value in raw.items():
        if not value:
            continue

        first = value[0]

        if key in LIST_KEYS:
            result[key] = [x for x in first.split(",") if x]
        else:
            result[key] = first

    return result