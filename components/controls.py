from dash import dcc, html
import dash_bootstrap_components as dbc
from datetime import date

def full_bar(panel_id: str, extras: list = None):
    elems = [
        dcc.Input(id=f"{panel_id}:ticker", type="text", placeholder="ticker", debounce=True, persistence=True, className="ctrl-input"),
        dcc.Dropdown(id=f"{panel_id}:expiry", options=[{"label":x,"value":x} for x in ["W1","W2","M1","M2","Q1"]], value="M1", persistence=True, className="ctrl-dd"),
        dcc.Dropdown(id=f"{panel_id}:delta", options=[{"label":l,"value":l} for l in ["±10d","±15d","±25d","±35d","50d"]], value="±25d", persistence=True, className="ctrl-dd"),
        dcc.DatePickerRange(id=f"{panel_id}:dates", start_date=date(2025, 1, 20), end_date=date(2025, 8, 27), persistence=True, className="ctrl-date"),
        dcc.Dropdown(id=f"{panel_id}:interval", options=[{"label":x,"value":x} for x in ["1m","5m","15m","1h","1d","1w"]], value="1d", persistence=True, className="ctrl-dd"),
    ]
    if extras:
        elems += extras
    return dbc.Row([dbc.Col(html.Div(e, className="ctrl-wrap"), lg="auto") for e in elems], className="ctrl-bar", align="center", justify="start")

def lean_bar(panel_id: str, extras: list = None):
    elems = [
        dcc.Input(id=f"{panel_id}:ticker", type="text", placeholder="ticker", debounce=True, persistence=True, className="ctrl-input"),
        dcc.DatePickerRange(id=f"{panel_id}:dates", start_date=date(2025, 1, 20), end_date=date(2025, 8, 27), persistence=True, className="ctrl-date"),
        dcc.Dropdown(id=f"{panel_id}:interval", options=[{"label":x,"value":x} for x in ["1m","5m","15m","1h","1d","1w"]], value="1d", persistence=True, className="ctrl-dd"),
    ]
    if extras:
        elems += extras
    return dbc.Row([dbc.Col(html.Div(e, className="ctrl-wrap"), lg="auto") for e in elems], className="ctrl-bar", align="center", justify="start")

def toggle(id_suffix: str, label: str, value: bool = False, panel_id: str = "panel"):
    return dbc.Checklist(
        id=f"{panel_id}:{id_suffix}",
        options=[{"label":label, "value":"on"}],
        value=["on"] if value else [],
        switch=True,
        persistence=True,
        className="ctrl-toggle",
    )

def slider(id_suffix: str, label: str, min_v: float, max_v: float, step: float, value, panel_id: str = "panel"):
    return html.Div([
        html.Small(label, className="ctrl-label"),
        dcc.Slider(id=f"{panel_id}:{id_suffix}", min=min_v, max=max_v, step=step, value=value, updatemode="mouseup", persistence=True),
    ], className="ctrl-slider")
