from dash import Dash, html, dcc, page_container, Input, Output, callback
from app.services.audit_service import get_last_refresh_ts

app = Dash(
    __name__,
    use_pages=True,
    suppress_callback_exceptions=True,
    title="BI Dashboard"
)

server = app.server

app.layout = html.Div(
    [
        dcc.Location(id="url"),
        dcc.Store(id="global-filter-store", storage_type="memory"),
        dcc.Download(id="claims-download-xlsx"),
        dcc.Interval(id="refresh-interval", interval=30 * 1000, n_intervals=0),

        html.Div(
            [
                html.Aside(
                    [
                        html.H2("BI Dashboard", style={"marginBottom": "24px"}),
                        dcc.Link("Overview", href="/", style={"display": "block", "marginBottom": "12px"}),
                        dcc.Link("Claims", href="/claims", style={"display": "block", "marginBottom": "12px"}),
                        dcc.Link("Details", href="/details", style={"display": "block", "marginBottom": "12px"}),
                    ],
                    style={
                        "width": "240px",
                        "padding": "20px",
                        "borderRight": "1px solid #e5e7eb",
                        "height": "100vh",
                        "position": "fixed",
                        "left": 0,
                        "top": 0,
                        "background": "#f8fafc"
                    }
                ),

                html.Div(
                    [
                        html.Div(
                            [
                                html.Div(
                                    [
                                        html.H1("Аналитический дашборд", style={"margin": 0}),
                                        html.Div("Локальный режим", style={"color": "#6b7280"})
                                    ]
                                ),
                                html.Div(
                                    [
                                        html.Div("Last refresh", style={"fontSize": "12px", "color": "#6b7280"}),
                                        html.Div(id="last-refresh-value", style={"fontWeight": "600"})
                                    ],
                                    style={"textAlign": "right"}
                                )
                            ],
                            style={
                                "display": "flex",
                                "justifyContent": "space-between",
                                "alignItems": "center",
                                "padding": "20px 24px",
                                "borderBottom": "1px solid #e5e7eb",
                                "background": "white",
                                "position": "sticky",
                                "top": 0,
                                "zIndex": 10
                            }
                        ),
                        html.Div(page_container, style={"padding": "24px"})
                    ],
                    style={"marginLeft": "240px"}
                )
            ]
        )
    ],
    style={"background": "#f3f4f6", "minHeight": "100vh"}
)

@callback(
    Output("last-refresh-value", "children"),
    Input("refresh-interval", "n_intervals"),
)
def update_last_refresh(_n):
    return get_last_refresh_ts()

if __name__ == "__main__":
    app.run(debug=True)