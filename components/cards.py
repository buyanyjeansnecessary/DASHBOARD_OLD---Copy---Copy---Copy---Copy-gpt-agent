from dash import html, dcc
import dash_bootstrap_components as dbc

def PanelCard(title: str, controls, body, panel_id: str):
    return dbc.Card(
        [
            dbc.CardHeader(html.Div([html.H6(title, className="card-title")], className="card-header-inner")),
            dbc.CardBody([
                html.Div(controls, className="card-controls"),
                dcc.Loading(id=f"{panel_id}:loading", type="default", children=html.Div(body, className="card-body"), className="card-loading"),
                html.Div(id=f"{panel_id}:error", className="card-error", style={"display":"none"}),
                html.Div(id=f"{panel_id}:empty", className="card-empty", style={"display":"none"}, children="no data"),
            ]),
        ],
        className="panel-card"
    )
