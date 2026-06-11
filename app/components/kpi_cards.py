from dash import html


def kpi_card(title: str, value_id: str, subtitle_id: str | None = None):
    children = [
        html.Div(
            title,
            style={
                "fontSize": "13px",
                "color": "#6b7280",
                "marginBottom": "8px",
                "lineHeight": "1.2"
            }
        ),
        html.Div(
            id=value_id,
            style={
                "fontSize": "28px",
                "fontWeight": "700",
                "color": "#111827",
                "lineHeight": "1.1"
            }
        ),
    ]

    if subtitle_id:
        children.append(
            html.Div(
                id=subtitle_id,
                style={
                    "fontSize": "12px",
                    "color": "#6b7280",
                    "marginTop": "8px"
                }
            )
        )

    return html.Div(
        children,
        style={
            "padding": "16px",
            "background": "white",
            "border": "1px solid #e5e7eb",
            "borderRadius": "12px",
            "boxShadow": "0 1px 2px rgba(0,0,0,0.04)"
        }
    )