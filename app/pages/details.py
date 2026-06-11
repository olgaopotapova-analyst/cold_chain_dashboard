import dash
from dash import html, dash_table, Input, Output, callback
from app.services.claims_service import get_claims_details_page
from app.services.url_state_service import decode_query_to_filter_state

dash.register_page(__name__, path="/details", name="Details")

layout = html.Div(
    [
        html.H2("Details", style={"marginBottom": "20px"}),
        html.Div(id="details-active-filters", style={"marginBottom": "12px", "color": "#6b7280"}),

        html.Div(
            [
                dash_table.DataTable(
                    id="details-table",
                    columns=[
                        {"name": "claim_date", "id": "claim_date"},
                        {"name": "claim_number", "id": "claim_number"},
                        {"name": "sku_name_raw", "id": "sku_name_raw"},
                        {"name": "vendor_name_raw", "id": "vendor_name_raw"},
                        {"name": "store_code_raw", "id": "store_code_raw"},
                        {"name": "store_name_raw", "id": "store_name_raw"},
                        {"name": "qty", "id": "qty"},
                        {"name": "uom", "id": "uom"},
                        {"name": "claim_type_code", "id": "claim_type_code"},
                        {"name": "claim_reason", "id": "claim_reason"},
                        {"name": "technologist_name", "id": "technologist_name"},
                    ],
                    data=[],
                    page_current=0,
                    page_size=20,
                    page_action="custom",
                    sort_action="custom",
                    sort_mode="multi",
                    sort_by=[],
                    filter_action="custom",
                    filter_query="",
                    style_table={"overflowX": "auto"},
                    style_cell={
                        "textAlign": "left",
                        "padding": "8px",
                        "fontSize": "13px",
                        "whiteSpace": "normal",
                        "height": "auto",
                        "minWidth": "120px",
                        "maxWidth": "240px"
                    },
                    style_header={
                        "backgroundColor": "#f3f4f6",
                        "fontWeight": "600"
                    }
                ),
                html.Div(id="details-row-count", style={"marginTop": "12px", "color": "#6b7280"})
            ],
            style={
                "background": "white",
                "padding": "16px",
                "border": "1px solid #e5e7eb",
                "borderRadius": "12px"
            }
        )
    ]
)

@callback(
    Output("details-table", "data"),
    Output("details-row-count", "children"),
    Output("details-active-filters", "children"),
    Input("details-table", "page_current"),
    Input("details-table", "page_size"),
    Input("details-table", "sort_by"),
    Input("details-table", "filter_query"),
    Input("url", "search"),
)
def update_details_table(page_current, page_size, sort_by, filter_query, search):
    try:
        filters = decode_query_to_filter_state(search)

        df, total_rows = get_claims_details_page(
            page_current=page_current,
            page_size=page_size,
            sort_by=sort_by,
            filter_query=filter_query,
            date_from=filters.get("start_date"),
            date_to=filters.get("end_date"),
            stores=filters.get("stores"),
            vendors=filters.get("vendors"),
            claim_types=filters.get("claim_types"),
            claim_reasons=filters.get("claim_reasons"),
            clicked_date=filters.get("clicked_date"),
        )

        active_filters = []
        for key in ["start_date", "end_date", "stores", "vendors", "claim_types", "claim_reasons", "clicked_date"]:
            value = filters.get(key)
            if value:
                active_filters.append(f"{key}={value}")

        filters_text = "Фильтры: " + "; ".join(active_filters) if active_filters else "Фильтры не заданы"

        return (
            df.to_dict("records"),
            f"Всего строк: {total_rows}",
            filters_text,
        )
    except Exception as e:
        return [], "Ошибка загрузки details", f"Ошибка: {e}"