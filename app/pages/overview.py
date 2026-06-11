import dash
from dash import html, dcc, dash_table, Input, Output, State, callback, ctx
from dash.exceptions import PreventUpdate
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from app.components.kpi_cards import kpi_card
from app.services.overview_service import (
    get_overview_filter_options,
    get_overview_kpis,
    get_overview_trend,
    get_claims_mix_by_bucket,
    get_claims_mix_vs_subformats,
    get_top_dimension,
    get_top_stores,
    export_overview_detail_xlsx,
)

dash.register_page(__name__, path="/", name="Главная")


def _fmt_int(value):
    try:
        return f"{int(round(value)):,}".replace(",", " ")
    except Exception:
        return "0"


def _fmt_money(value):
    try:
        return f"{value:,.0f} ₽".replace(",", " ")
    except Exception:
        return "0 ₽"


def build_empty_figure(title: str):
    fig = go.Figure()
    fig.update_layout(
        title=title,
        paper_bgcolor="white",
        plot_bgcolor="white",
        margin=dict(l=20, r=20, t=50, b=20),
        annotations=[
            dict(
                text="Нет данных",
                x=0.5,
                y=0.5,
                showarrow=False,
                xref="paper",
                yref="paper",
                font=dict(size=16, color="#6b7280")
            )
        ]
    )
    return fig


def build_combo_figure(df: pd.DataFrame):
    if df is None or df.empty:
        return build_empty_figure("Динамика обращений и обращений на 10 тыс продаж")

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=df["period"],
            y=df["claims_cnt"],
            name="Количество обращений",
            marker_color="#0f766e"
        ),
        secondary_y=False
    )
    fig.add_trace(
        go.Scatter(
            x=df["period"],
            y=df["claims_per_10k_sales"],
            name="Обращений на 10 тыс продаж",
            mode="lines+markers",
            line=dict(color="#dc2626", width=3)
        ),
        secondary_y=True
    )
    fig.update_layout(
        title="Динамика обращений и обращений на 10 тыс продаж",
        paper_bgcolor="white",
        plot_bgcolor="white",
        margin=dict(l=20, r=20, t=50, b=20),
        legend=dict(orientation="h", y=1.12, x=0)
    )
    fig.update_yaxes(title_text="Количество обращений", secondary_y=False)
    fig.update_yaxes(title_text="На 10 тыс шт продаж", secondary_y=True)
    return fig


def build_mix_figure(df: pd.DataFrame, drill_mode: str):
    if df is None or df.empty:
        title = "Обращения ДС vs ВС" if drill_mode == "top_level" else "Детализация ВС по подформатам"
        return build_empty_figure(title)

    title = "Обращения ДС vs ВС" if drill_mode == "top_level" else "Детализация ВС по подформатам"

    fig = px.pie(
        df,
        names="bucket",
        values="claims_cnt",
        hole=0.55,
        title=title
    )
    fig.update_traces(textposition="inside", textinfo="percent+label+value")
    fig.update_layout(
        paper_bgcolor="white",
        margin=dict(l=20, r=20, t=50, b=20),
        showlegend=True
    )
    return fig


def build_top_bar(df: pd.DataFrame, title: str):
    if df is None or df.empty:
        return build_empty_figure(title)

    fig = px.bar(
        df.sort_values("claims_cnt", ascending=True),
        x="claims_cnt",
        y="bucket",
        orientation="h",
        title=title
    )
    fig.update_layout(
        paper_bgcolor="white",
        plot_bgcolor="white",
        margin=dict(l=20, r=20, t=50, b=20),
        yaxis={"categoryorder": "total ascending"}
    )
    return fig


layout = html.Div(
    [
        dcc.Store(id="overview-format-drill-store", data={"mode": "top_level"}),
        dcc.Download(id="overview-download-xlsx"),

        html.Div(
            [
                html.Div(
                    [
                        html.H2("Главная", style={"marginBottom": "4px"}),
                        html.Div(
                            "Обзор KPI, структуры продаж и обращений",
                            id="overview-last-refresh",
                            style={"color": "#6b7280", "fontSize": "13px"}
                        )
                    ]
                ),
                html.Div(
                    [
                        dcc.RadioItems(
                            id="overview-grain",
                            options=[
                                {"label": "Дни", "value": "day"},
                                {"label": "Недели", "value": "week"},
                                {"label": "Месяцы", "value": "month"},
                            ],
                            value="day",
                            inline=True
                        ),
                        dcc.Dropdown(
                            id="overview-store-rank-metric",
                            options=[
                                {"label": "Ранжировать по количеству обращений", "value": "claims_cnt"},
                                {"label": "Ранжировать по обращениям на 10k продаж", "value": "claims_per_10k_sales"},
                            ],
                            value="claims_cnt",
                            clearable=False,
                            style={"width": "360px", "marginLeft": "12px"}
                        ),
                        html.Button(
                            "Назад к ДС/ВС",
                            id="overview-back-mix-btn",
                            n_clicks=0,
                            type="button",
                            style={
                                "padding": "10px 14px",
                                "border": "none",
                                "borderRadius": "8px",
                                "background": "#E5E7EB",
                                "cursor": "pointer",
                                "marginLeft": "12px"
                            }
                        ),
                        html.Button(
                            "Экспорт XLSX",
                            id="overview-export-btn",
                            n_clicks=0,
                            type="button",
                            style={
                                "padding": "10px 14px",
                                "border": "none",
                                "borderRadius": "8px",
                                "background": "#1d4ed8",
                                "color": "white",
                                "cursor": "pointer",
                                "marginLeft": "12px"
                            }
                        ),
                    ],
                    style={"display": "flex", "alignItems": "center", "gap": "8px"}
                )
            ],
            style={
                "display": "flex",
                "justifyContent": "space-between",
                "alignItems": "center",
                "marginBottom": "20px"
            }
        ),

        html.Div(
            [
                html.Div(
                    [
                        html.Label("Период"),
                        dcc.DatePickerRange(
                            id="overview-date-range",
                            start_date=None,
                            end_date=None,
                            display_format="YYYY-MM-DD"
                        )
                    ]
                ),
                html.Div(
                    [
                        html.Label("Регион"),
                        dcc.Dropdown(id="overview-region-filter", options=[], value=[], multi=True)
                    ]
                ),
                html.Div(
                    [
                        html.Label("ТТ"),
                        dcc.Dropdown(id="overview-store-filter", options=[], value=[], multi=True)
                    ]
                ),
                html.Div(
                    [
                        html.Label("Производитель"),
                        dcc.Dropdown(id="overview-vendor-filter", options=[], value=[], multi=True)
                    ]
                ),
                html.Div(
                    [
                        html.Label("Группа"),
                        dcc.Dropdown(id="overview-group-filter", options=[], value=[], multi=True)
                    ]
                ),
                html.Div(
                    [
                        html.Label("Подгруппа"),
                        dcc.Dropdown(id="overview-subgroup-filter", options=[], value=[], multi=True)
                    ]
                ),
                html.Div(
                    [
                        html.Label("Товар"),
                        dcc.Dropdown(id="overview-sku-filter", options=[], value=[], multi=True)
                    ]
                ),
                html.Div(
                    [
                        html.Label("Выведен"),
                        dcc.Dropdown(
                            id="overview-withdrawn-filter",
                            options=[
                                {"label": "Все", "value": "all"},
                                {"label": "Да", "value": "yes"},
                                {"label": "Нет", "value": "no"},
                            ],
                            value="all",
                            clearable=False
                        )
                    ]
                ),
            ],
            style={
                "display": "grid",
                "gridTemplateColumns": "repeat(8, 1fr)",
                "gap": "16px",
                "marginBottom": "20px",
                "alignItems": "end"
            }
        ),

        html.Div(
            [
                kpi_card("Количество обращений за период", "ov-kpi-claims"),
                kpi_card("Продажи, шт", "ov-kpi-sales-qty"),
                kpi_card("Выручка, руб с НДС", "ov-kpi-revenue"),
                kpi_card("Маржа с НДС", "ov-kpi-margin"),
                kpi_card("Списания по сроку", "ov-kpi-writeoff-expiry", "ov-kpi-writeoff-expiry-sub"),
                kpi_card("Списания по качеству", "ov-kpi-writeoff-quality", "ov-kpi-writeoff-quality-sub"),
                kpi_card("Списания срок+кач", "ov-kpi-writeoff-total", "ov-kpi-writeoff-total-sub"),
                kpi_card("Продажи ЗЦ", "ov-kpi-zc-sales", "ov-kpi-zc-sales-sub"),
                kpi_card("Обращения на 10 тыс шт продаж", "ov-kpi-claims-per-10k"),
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
                html.Div([dcc.Graph(id="overview-trend-chart", figure=build_empty_figure("Динамика"))],
                         style={"background": "white", "padding": "16px", "border": "1px solid #e5e7eb", "borderRadius": "12px"}),
                html.Div([dcc.Graph(id="overview-mix-chart", figure=build_empty_figure("Продажи ДС vs ВС"))],
                         style={"background": "white", "padding": "16px", "border": "1px solid #e5e7eb", "borderRadius": "12px"}),
            ],
            style={"display": "grid", "gridTemplateColumns": "1.5fr 1fr", "gap": "16px", "marginBottom": "24px"}
        ),

        html.Div(
            [
                html.Div([dcc.Graph(id="overview-top-groups", figure=build_empty_figure("Топ-10 групп"))], style={"background": "white", "padding": "16px", "border": "1px solid #e5e7eb", "borderRadius": "12px"}),
                html.Div([dcc.Graph(id="overview-top-subgroups", figure=build_empty_figure("Топ-10 подгрупп"))], style={"background": "white", "padding": "16px", "border": "1px solid #e5e7eb", "borderRadius": "12px"}),
                html.Div([dcc.Graph(id="overview-top-vendors", figure=build_empty_figure("Топ-10 производителей"))], style={"background": "white", "padding": "16px", "border": "1px solid #e5e7eb", "borderRadius": "12px"}),
                html.Div([dcc.Graph(id="overview-top-skus", figure=build_empty_figure("Топ-10 товаров"))], style={"background": "white", "padding": "16px", "border": "1px solid #e5e7eb", "borderRadius": "12px"}),
            ],
            style={"display": "grid", "gridTemplateColumns": "repeat(2, 1fr)", "gap": "16px", "marginBottom": "24px"}
        ),

        html.Div(
            [
                html.Div(
                    [
                        html.H3("Топ-30 ВС по количеству обращений", style={"marginBottom": "12px"}),
                        dash_table.DataTable(
                            id="overview-top-vs-table",
                            columns=[],
                            data=[],
                            page_size=30,
                            style_table={"overflowX": "auto"},
                            style_cell={"textAlign": "left", "padding": "8px", "fontSize": "13px"},
                            style_header={"backgroundColor": "#f3f4f6", "fontWeight": "600"},
                        )
                    ],
                    style={"background": "white", "padding": "16px", "border": "1px solid #e5e7eb", "borderRadius": "12px"}
                ),
                html.Div(
                    [
                        html.H3("Топ-30 ДС по количеству обращений", style={"marginBottom": "12px"}),
                        dash_table.DataTable(
                            id="overview-top-ds-table",
                            columns=[],
                            data=[],
                            page_size=30,
                            style_table={"overflowX": "auto"},
                            style_cell={"textAlign": "left", "padding": "8px", "fontSize": "13px"},
                            style_header={"backgroundColor": "#f3f4f6", "fontWeight": "600"},
                        )
                    ],
                    style={"background": "white", "padding": "16px", "border": "1px solid #e5e7eb", "borderRadius": "12px"}
                ),
            ],
            style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "16px"}
        )
    ]
)


@callback(
    Output("overview-date-range", "start_date"),
    Output("overview-date-range", "end_date"),
    Output("overview-region-filter", "options"),
    Output("overview-store-filter", "options"),
    Output("overview-vendor-filter", "options"),
    Output("overview-group-filter", "options"),
    Output("overview-subgroup-filter", "options"),
    Output("overview-sku-filter", "options"),
    Input("overview-date-range", "id"),
)
def load_initial_filter_options(_):
    try:
        opts = get_overview_filter_options({})
        return (
            opts["min_date"],
            opts["max_date"],
            [{"label": x, "value": x} for x in opts["regions"]],
            [{"label": x, "value": x} for x in opts["stores"]],
            [{"label": x, "value": x} for x in opts["vendors"]],
            [{"label": x, "value": x} for x in opts["groups"]],
            [{"label": x, "value": x} for x in opts["subgroups"]],
            [{"label": x, "value": x} for x in opts["skus"]],
        )
    except Exception as e:
        print("load_initial_filter_options error:", repr(e))
        return None, None, [], [], [], [], [], []

@callback(
    Output("overview-region-filter", "options", allow_duplicate=True),
    Output("overview-store-filter", "options", allow_duplicate=True),
    Output("overview-vendor-filter", "options", allow_duplicate=True),
    Output("overview-group-filter", "options", allow_duplicate=True),
    Output("overview-subgroup-filter", "options", allow_duplicate=True),
    Output("overview-sku-filter", "options", allow_duplicate=True),
    Input("overview-date-range", "start_date"),
    Input("overview-date-range", "end_date"),
    Input("overview-region-filter", "value"),
    Input("overview-store-filter", "value"),
    Input("overview-vendor-filter", "value"),
    Input("overview-group-filter", "value"),
    Input("overview-subgroup-filter", "value"),
    Input("overview-sku-filter", "value"),
    prevent_initial_call=True,
)
def update_filter_options(start_date, end_date, regions, stores, vendors, groups, subgroups, skus):
    try:
        filters = {
            "start_date": start_date,
            "end_date": end_date,
            "regions": regions or [],
            "stores": stores or [],
            "vendors": vendors or [],
            "groups": groups or [],
            "subgroups": subgroups or [],
            "skus": skus or [],
        }
        opts = get_overview_filter_options(filters)

        return (
            [{"label": x, "value": x} for x in opts["regions"]],
            [{"label": x, "value": x} for x in opts["stores"]],
            [{"label": x, "value": x} for x in opts["vendors"]],
            [{"label": x, "value": x} for x in opts["groups"]],
            [{"label": x, "value": x} for x in opts["subgroups"]],
            [{"label": x, "value": x} for x in opts["skus"]],
        )
    except Exception as e:
        print("update_filter_options error:", repr(e))
        return [], [], [], [], [], []

@callback(
    Output("overview-format-drill-store", "data"),
    Input("overview-mix-chart", "clickData"),
    Input("overview-back-mix-btn", "n_clicks"),
    State("overview-format-drill-store", "data"),
    prevent_initial_call=True,
)
def update_mix_drill(click_data, back_clicks, current_state):
    trigger = ctx.triggered_id
    current_mode = (current_state or {}).get("mode", "top_level")

    if trigger == "overview-back-mix-btn":
        return {"mode": "top_level"}

    if trigger == "overview-mix-chart" and click_data and click_data.get("points"):
        label = click_data["points"][0].get("label")
        if current_mode == "top_level" and label == "ВС":
            return {"mode": "vs_subformats"}

    raise PreventUpdate

@callback(
    Output("ov-kpi-claims", "children"),
    Output("ov-kpi-sales-qty", "children"),
    Output("ov-kpi-revenue", "children"),
    Output("ov-kpi-margin", "children"),
    Output("ov-kpi-writeoff-expiry", "children"),
    Output("ov-kpi-writeoff-expiry-sub", "children"),
    Output("ov-kpi-writeoff-quality", "children"),
    Output("ov-kpi-writeoff-quality-sub", "children"),
    Output("ov-kpi-writeoff-total", "children"),
    Output("ov-kpi-writeoff-total-sub", "children"),
    Output("ov-kpi-zc-sales", "children"),
    Output("ov-kpi-zc-sales-sub", "children"),
    Output("ov-kpi-claims-per-10k", "children"),
    Output("overview-trend-chart", "figure"),
    Output("overview-mix-chart", "figure"),
    Output("overview-top-groups", "figure"),
    Output("overview-top-subgroups", "figure"),
    Output("overview-top-vendors", "figure"),
    Output("overview-top-skus", "figure"),
    Output("overview-top-vs-table", "columns"),
    Output("overview-top-vs-table", "data"),
    Output("overview-top-ds-table", "columns"),
    Output("overview-top-ds-table", "data"),
    Input("overview-date-range", "start_date"),
    Input("overview-date-range", "end_date"),
    Input("overview-region-filter", "value"),
    Input("overview-store-filter", "value"),
    Input("overview-vendor-filter", "value"),
    Input("overview-group-filter", "value"),
    Input("overview-subgroup-filter", "value"),
    Input("overview-sku-filter", "value"),
    Input("overview-withdrawn-filter", "value"),
    Input("overview-grain", "value"),
    Input("overview-store-rank-metric", "value"),
    Input("overview-format-drill-store", "data"),
)
def update_overview(
    start_date,
    end_date,
    regions,
    stores,
    vendors,
    groups,
    subgroups,
    skus,
    withdrawn,
    grain,
    rank_metric,
    drill_state,
):
    try:
        withdrawn_value = None
        if withdrawn == "yes":
            withdrawn_value = True
        elif withdrawn == "no":
            withdrawn_value = False

        filters = {
            "start_date": start_date,
            "end_date": end_date,
            "regions": regions or [],
            "stores": stores or [],
            "vendors": vendors or [],
            "groups": groups or [],
            "subgroups": subgroups or [],
            "skus": skus or [],
            "is_withdrawn": withdrawn_value,
        }

        drill_mode = (drill_state or {}).get("mode", "top_level")

        kpis = get_overview_kpis(filters)
        trend_df = get_overview_trend(filters, grain=grain)

        if drill_mode == "vs_subformats":
            mix_df = get_claims_mix_vs_subformats(filters)
        else:
            mix_df = get_claims_mix_by_bucket(filters)

        top_groups_df = get_top_dimension(filters, "group_name", 10)
        top_subgroups_df = get_top_dimension(filters, "subgroup_name", 10)
        top_vendors_df = get_top_dimension(filters, "vendor_name", 10)
        top_skus_df = get_top_dimension(filters, "sku_name", 10)
        top_vs_df = get_top_stores(filters, "ВС", rank_metric, 30)
        top_ds_df = get_top_stores(filters, "ДС", rank_metric, 30)

        return (
            _fmt_int(kpis["claims_cnt"]),
            _fmt_int(kpis["sales_qty"]),
            _fmt_money(kpis["revenue_amount_vat"]),
            _fmt_money(kpis["margin_amount_vat"]),
            _fmt_int(kpis["writeoff_expiry_qty"]),
            _fmt_money(kpis["writeoff_expiry_cost_vat"]),
            _fmt_int(kpis["writeoff_quality_qty"]),
            _fmt_money(kpis["writeoff_quality_cost_vat"]),
            _fmt_int(kpis["writeoff_total_qty"]),
            _fmt_money(kpis["writeoff_total_cost_vat"]),
            _fmt_int(kpis["zc_sales_qty"]),
            _fmt_money(kpis["zc_sales_amount"]),
            round(kpis["claims_per_10k_sales"], 2),
            build_combo_figure(trend_df),
            build_mix_figure(mix_df, drill_mode),
            build_top_bar(top_groups_df, "Топ-10 групп по количеству обращений"),
            build_top_bar(top_subgroups_df, "Топ-10 подгрупп по количеству обращений"),
            build_top_bar(top_vendors_df, "Топ-10 производителей по количеству обращений"),
            build_top_bar(top_skus_df, "Топ-10 товаров по количеству обращений"),
            [{"name": c, "id": c} for c in top_vs_df.columns],
            top_vs_df.to_dict("records"),
            [{"name": c, "id": c} for c in top_ds_df.columns],
            top_ds_df.to_dict("records"),
        )
    except Exception as e:
        print("update_overview error:", repr(e))
        empty_fig = build_empty_figure("Нет данных")
        return (
            "0", "0", "0 ₽", "0 ₽",
            "0", "0 ₽",
            "0", "0 ₽",
            "0", "0 ₽",
            "0", "0 ₽",
            "0",
            empty_fig,
            empty_fig,
            empty_fig,
            empty_fig,
            empty_fig,
            empty_fig,
            [],
            [],
            [],
            [],
        )

@callback(
    Output("overview-download-xlsx", "data"),
    Input("overview-export-btn", "n_clicks"),
    State("overview-date-range", "start_date"),
    State("overview-date-range", "end_date"),
    State("overview-region-filter", "value"),
    State("overview-store-filter", "value"),
    State("overview-vendor-filter", "value"),
    State("overview-group-filter", "value"),
    State("overview-subgroup-filter", "value"),
    State("overview-sku-filter", "value"),
    State("overview-withdrawn-filter", "value"),
    prevent_initial_call=True,
)
def export_overview(n_clicks, start_date, end_date, regions, stores, vendors, groups, subgroups, skus, withdrawn):
    if not n_clicks or ctx.triggered_id != "overview-export-btn":
        raise PreventUpdate

    withdrawn_value = None
    if withdrawn == "yes":
        withdrawn_value = True
    elif withdrawn == "no":
        withdrawn_value = False

    filters = {
        "start_date": start_date,
        "end_date": end_date,
        "regions": regions or [],
        "stores": stores or [],
        "vendors": vendors or [],
        "groups": groups or [],
        "subgroups": subgroups or [],
        "skus": skus or [],
        "is_withdrawn": withdrawn_value,
    }

    try:
        file_bytes = export_overview_detail_xlsx(filters)
        return dcc.send_bytes(lambda buffer: buffer.write(file_bytes), "overview_export.xlsx")
    except Exception:
        raise PreventUpdate
    
