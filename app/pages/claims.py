import dash
from dash import html, dcc, dash_table, Input, Output, State, callback, ctx
from dash.exceptions import PreventUpdate
import plotly.express as px
import pandas as pd

from app.services.claims_service import (
    get_filter_options_filtered,
    get_claims_kpis_filtered,
    get_claims_daily,
    get_claims_reasons,
    get_claims_details,
)
from app.services.url_state_service import encode_filter_state_to_query

dash.register_page(__name__, path="/claims", name="Claims")

base_options = get_filter_options_filtered()


def build_kpi_card(title, id_value):
    return html.Div(
        [
            html.Div(
                title,
                style={"fontSize": "14px", "color": "#6b7280", "marginBottom": "8px"}
            ),
            html.Div(
                id=id_value,
                style={"fontSize": "28px", "fontWeight": "700"}
            )
        ],
        style={
            "padding": "16px",
            "background": "white",
            "border": "1px solid #e5e7eb",
            "borderRadius": "12px",
            "boxShadow": "0 1px 2px rgba(0,0,0,0.04)"
        }
    )


layout = html.Div(
    [
        dcc.Store(id="claims-drill-store", data={"clicked_date": None, "claim_reason": None}),

        html.H2("Обращения", style={"marginBottom": "20px"}),

        html.Div(
            [
                html.Div(
                    [
                        html.Label("Период"),
                        dcc.DatePickerRange(
                            id="claims-date-range",
                            start_date=base_options["min_date"],
                            end_date=base_options["max_date"],
                            display_format="YYYY-MM-DD"
                        )
                    ]
                ),
                html.Div(
                    [
                        html.Label("ТТ"),
                        dcc.Dropdown(
                            id="claims-store-filter",
                            options=[{"label": x, "value": x} for x in base_options["stores"]],
                            value=[],
                            multi=True
                        )
                    ]
                ),
                html.Div(
                    [
                        html.Label("Производитель"),
                        dcc.Dropdown(
                            id="claims-vendor-filter",
                            options=[{"label": x, "value": x} for x in base_options["vendors"]],
                            value=[],
                            multi=True
                        )
                    ]
                ),
                html.Div(
                    [
                        html.Label("Тип жалобы"),
                        dcc.Dropdown(
                            id="claims-type-filter",
                            options=[{"label": x, "value": x} for x in base_options["claim_types"]],
                            value=[],
                            multi=True
                        )
                    ]
                ),
                html.Div(
                    [
                        html.Label("Причина"),
                        dcc.Dropdown(
                            id="claims-reason-filter",
                            options=[{"label": x, "value": x} for x in base_options["claim_reasons"]],
                            value=[],
                            multi=True
                        )
                    ]
                ),
            ],
            style={
                "display": "grid",
                "gridTemplateColumns": "1fr 1fr 1fr 1fr 1fr",
                "gap": "16px",
                "marginBottom": "16px",
                "alignItems": "end"
            }
        ),

        html.Div(
            [
                html.Button(
                    "Сбросить drill-down",
                    id="claims-reset-drill-btn",
                    n_clicks=0,
                    type="button",
                    style={
                        "padding": "10px 16px",
                        "background": "#e5e7eb",
                        "color": "#111827",
                        "border": "none",
                        "borderRadius": "8px",
                        "cursor": "pointer",
                        "marginRight": "12px"
                    }
                ),
                dcc.Link(
                    "Открыть Details",
                    id="claims-open-details-link",
                    href="/details",
                    refresh=False,
                    style={
                        "display": "inline-block",
                        "padding": "10px 16px",
                        "background": "#059669",
                        "color": "white",
                        "textDecoration": "none",
                        "borderRadius": "8px",
                        "marginRight": "12px"
                    }
                ),
                html.Button(
                    "Экспорт XLSX",
                    id="claims-export-xlsx-btn",
                    n_clicks=0,
                    type="button",
                    style={
                        "padding": "10px 16px",
                        "background": "#1d4ed8",
                        "color": "white",
                        "border": "none",
                        "borderRadius": "8px",
                        "cursor": "pointer"
                    }
                ),
            ],
            style={"marginBottom": "24px"}
        ),

        html.Div(
            id="claims-drill-indicator",
            style={"marginBottom": "16px", "color": "#374151"}
        ),

        html.Div(
            [
                build_kpi_card("Всего обращений", "claims-kpi-total"),
                build_kpi_card("Уникальные обращения", "claims-kpi-unique"),
                build_kpi_card("ТТ", "claims-kpi-stores"),
                build_kpi_card("SKU", "claims-kpi-sku"),
                build_kpi_card("Производители", "claims-kpi-vendors"),
                build_kpi_card("Сумма количества", "claims-kpi-qty"),
            ],
            style={
                "display": "grid",
                "gridTemplateColumns": "repeat(3, 1fr)",
                "gap": "16px",
                "marginBottom": "24px"
            }
        ),

        html.Div(
            [
                html.Div(
                    [dcc.Graph(id="claims-daily-chart")],
                    style={
                        "background": "white",
                        "padding": "16px",
                        "border": "1px solid #e5e7eb",
                        "borderRadius": "12px"
                    }
                ),
                html.Div(
                    [dcc.Graph(id="claims-reason-chart")],
                    style={
                        "background": "white",
                        "padding": "16px",
                        "border": "1px solid #e5e7eb",
                        "borderRadius": "12px"
                    }
                ),
            ],
            style={
                "display": "grid",
                "gridTemplateColumns": "1.4fr 1fr",
                "gap": "16px",
                "marginBottom": "24px"
            }
        ),

        html.Div(
            [
                html.H3("Детали обращений", style={"marginBottom": "12px"}),
                dash_table.DataTable(
                    id="claims-detail-table",
                    columns=[],
                    data=[],
                    page_size=15,
                    sort_action="native",
                    filter_action="native",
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
                )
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
    Output("claims-store-filter", "options"),
    Output("claims-vendor-filter", "options"),
    Output("claims-type-filter", "options"),
    Output("claims-reason-filter", "options"),
    Input("claims-date-range", "start_date"),
    Input("claims-date-range", "end_date"),
    Input("claims-store-filter", "value"),
    Input("claims-vendor-filter", "value"),
    Input("claims-type-filter", "value"),
)
def update_filter_options(start_date, end_date, stores, vendors, claim_types):
    opts = get_filter_options_filtered(start_date, end_date, stores, vendors, claim_types)

    return (
        [{"label": x, "value": x} for x in opts["stores"]],
        [{"label": x, "value": x} for x in opts["vendors"]],
        [{"label": x, "value": x} for x in opts["claim_types"]],
        [{"label": x, "value": x} for x in opts["claim_reasons"]],
    )


@callback(
    Output("claims-drill-store", "data"),
    Input("claims-daily-chart", "clickData"),
    Input("claims-reason-chart", "clickData"),
    Input("claims-reset-drill-btn", "n_clicks"),
    State("claims-drill-store", "data"),
    prevent_initial_call=True,
)
def update_drill_state(daily_click, reason_click, reset_clicks, current_state):
    trigger = ctx.triggered_id
    current_state = current_state or {"clicked_date": None, "claim_reason": None}

    if trigger == "claims-reset-drill-btn":
        return {"clicked_date": None, "claim_reason": None}

    if trigger == "claims-daily-chart" and daily_click and daily_click.get("points"):
        clicked_date = daily_click["points"][0]["x"]
        return {
            "clicked_date": clicked_date,
            "claim_reason": current_state.get("claim_reason")
        }

    if trigger == "claims-reason-chart" and reason_click and reason_click.get("points"):
        clicked_reason = reason_click["points"][0]["y"]
        return {
            "clicked_date": current_state.get("clicked_date"),
            "claim_reason": clicked_reason
        }

    raise PreventUpdate


@callback(
    Output("claims-drill-indicator", "children"),
    Input("claims-drill-store", "data"),
)
def render_drill_indicator(drill_state):
    if not drill_state:
        return "Drill-down не активен"

    clicked_date = drill_state.get("clicked_date")
    claim_reason = drill_state.get("claim_reason")

    parts = []
    if clicked_date:
        parts.append(f"Дата: {clicked_date}")
    if claim_reason:
        parts.append(f"Причина: {claim_reason}")

    if not parts:
        return "Drill-down не активен"

    return "Drill-down: " + " | ".join(parts)


@callback(
    Output("claims-kpi-total", "children"),
    Output("claims-kpi-unique", "children"),
    Output("claims-kpi-stores", "children"),
    Output("claims-kpi-sku", "children"),
    Output("claims-kpi-vendors", "children"),
    Output("claims-kpi-qty", "children"),
    Output("claims-daily-chart", "figure"),
    Output("claims-reason-chart", "figure"),
    Output("claims-detail-table", "columns"),
    Output("claims-detail-table", "data"),
    Input("claims-date-range", "start_date"),
    Input("claims-date-range", "end_date"),
    Input("claims-store-filter", "value"),
    Input("claims-vendor-filter", "value"),
    Input("claims-type-filter", "value"),
    Input("claims-reason-filter", "value"),
    Input("claims-drill-store", "data"),
)
def update_claims_page(start_date, end_date, stores, vendors, claim_types, claim_reasons, drill_state):
    clicked_date = (drill_state or {}).get("clicked_date")
    drilled_reason = (drill_state or {}).get("claim_reason")

    effective_reasons = claim_reasons or []
    if drilled_reason and drilled_reason not in effective_reasons:
        effective_reasons = effective_reasons + [drilled_reason]

    kpis = get_claims_kpis_filtered(
        start_date, end_date, stores, vendors, claim_types, effective_reasons, clicked_date
    )
    daily_df = get_claims_daily(
        start_date, end_date, stores, vendors, claim_types, effective_reasons, clicked_date
    )
    reason_df = get_claims_reasons(
        start_date, end_date, stores, vendors, claim_types, effective_reasons, clicked_date
    )
    detail_df = get_claims_details(
        start_date, end_date, stores, vendors, claim_types, effective_reasons, clicked_date
    )

    fig_daily = px.line(
        daily_df,
        x="claim_date",
        y="claims_cnt",
        markers=True,
        title="Обращения по дням"
    )
    fig_daily.update_layout(
        paper_bgcolor="white",
        plot_bgcolor="white",
        margin=dict(l=20, r=20, t=50, b=20)
    )

    fig_reason = px.bar(
        reason_df,
        x="claims_cnt",
        y="claim_reason",
        orientation="h",
        title="Топ причин обращений"
    )
    fig_reason.update_layout(
        paper_bgcolor="white",
        plot_bgcolor="white",
        margin=dict(l=20, r=20, t=50, b=20),
        yaxis={"categoryorder": "total ascending"}
    )

    return (
        str(kpis["claims_cnt"]),
        str(kpis["unique_claims_cnt"]),
        str(kpis["store_cnt"]),
        str(kpis["sku_cnt"]),
        str(kpis["vendor_cnt"]),
        str(round(kpis["qty_sum"], 2)),
        fig_daily,
        fig_reason,
        [{"name": c, "id": c} for c in detail_df.columns],
        detail_df.to_dict("records"),
    )


@callback(
    Output("global-filter-store", "data"),
    Input("claims-date-range", "start_date"),
    Input("claims-date-range", "end_date"),
    Input("claims-store-filter", "value"),
    Input("claims-vendor-filter", "value"),
    Input("claims-type-filter", "value"),
    Input("claims-reason-filter", "value"),
    Input("claims-drill-store", "data"),
)
def sync_global_filter_store(start_date, end_date, stores, vendors, claim_types, claim_reasons, drill_state):
    drill_state = drill_state or {}
    return {
        "start_date": start_date,
        "end_date": end_date,
        "stores": stores or [],
        "vendors": vendors or [],
        "claim_types": claim_types or [],
        "claim_reasons": claim_reasons or [],
        "clicked_date": drill_state.get("clicked_date"),
        "claim_reason_drill": drill_state.get("claim_reason"),
    }


@callback(
    Output("claims-open-details-link", "href"),
    Input("global-filter-store", "data"),
)
def update_details_link(global_state):
    query = encode_filter_state_to_query(global_state or {})
    return f"/details{query}"


@callback(
    Output("claims-download-xlsx", "data"),
    Input("claims-export-xlsx-btn", "n_clicks"),
    State("claims-date-range", "start_date"),
    State("claims-date-range", "end_date"),
    State("claims-store-filter", "value"),
    State("claims-vendor-filter", "value"),
    State("claims-type-filter", "value"),
    State("claims-reason-filter", "value"),
    State("claims-drill-store", "data"),
    prevent_initial_call=True,
)
def export_claims_xlsx(n_clicks, start_date, end_date, stores, vendors, claim_types, claim_reasons, drill_state):
    if not n_clicks or ctx.triggered_id != "claims-export-xlsx-btn":
        raise PreventUpdate

    clicked_date = (drill_state or {}).get("clicked_date")
    drilled_reason = (drill_state or {}).get("claim_reason")

    effective_reasons = claim_reasons or []
    if drilled_reason and drilled_reason not in effective_reasons:
        effective_reasons = effective_reasons + [drilled_reason]

    df = get_claims_details(
        start_date, end_date, stores, vendors, claim_types, effective_reasons, clicked_date
    )

    def write_xlsx(bytes_io):
        with pd.ExcelWriter(bytes_io, engine="xlsxwriter") as writer:
            df.to_excel(writer, index=False, sheet_name="Claims")

            workbook = writer.book
            worksheet = writer.sheets["Claims"]

            header_fmt = workbook.add_format({
                "bold": True,
                "bg_color": "#E5E7EB",
                "border": 1
            })

            for col_num, col_name in enumerate(df.columns):
                worksheet.write(0, col_num, col_name, header_fmt)

                if len(df):
                    max_data_len = int(df[col_name].fillna("").astype(str).str.len().max())
                    max_len = max(len(str(col_name)), max_data_len)
                else:
                    max_len = len(str(col_name))

                worksheet.set_column(col_num, col_num, min(max_len + 2, 40))

    return dcc.send_bytes(write_xlsx, "claims_export.xlsx")