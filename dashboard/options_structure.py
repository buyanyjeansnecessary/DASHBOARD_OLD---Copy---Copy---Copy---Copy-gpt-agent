# dashboards/options_structure.py — cleaned (no mocks), wired to live loaders
from dash import html, dcc, Input, Output
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np

from components.cards import PanelCard
from components.controls import full_bar, lean_bar, slider, toggle
from components.graphs import ThemedGraph
from components.theme import apply_theme
from components.loaders import (
    load_vols_series,
    rolling_percentile,
    rolling_zscore,
)
from components import utils


def layout():
    # global (ticker/date/interval only) — options structure has independent controls
    g = "opt:ctrl"
    global_bar = lean_bar(g)

    # panel a — wings cheap/rich
    a = "opt:wings"
    a_controls = html.Div([
        dbc.Row([
            dbc.Col(dcc.Dropdown(id=f"{a}:expiry",
                                 options=[{"label":x,"value":x} for x in ["W1","W2","M1","M2","Q1"]],
                                 value="M1", persistence=True), lg=2),
            dbc.Col(dcc.Dropdown(id=f"{a}:delta",
                                 options=[{"label":l,"value":l} for l in ["±10d","±15d","±25d","±35d","50d"]],
                                 value="±25d", persistence=True), lg=2),
            dbc.Col(dcc.Dropdown(id=f"{a}:cpdir",
                                 options=[{"label":"C-P","value":"C-P"},{"label":"P-C","value":"P-C"}],
                                 value="C-P", persistence=True), lg=2),
            dbc.Col(dcc.Dropdown(id=f"{a}:metric",
                                 options=[{"label":"spread","value":"spread"},{"label":"ratio","value":"ratio"}],
                                 value="spread", persistence=True), lg=2),
            dbc.Col(dcc.Dropdown(id=f"{a}:tenors",
                                 options=[{"label":t,"value":t} for t in ["1W","1M","3M","6M"]],
                                 value=["1W","1M"], multi=True, persistence=True), lg=3),
            dbc.Col(toggle("atmnorm","normalize by ATM", False, a), lg=1),
        ], className="g-2")
    ])
    a_card = PanelCard("wings cheap/rich (C‑P / P‑C)", a_controls, ThemedGraph(f"{a}:graph", 320), a)

    # panel b — 25Δ risk reversal
    b = "opt:rr25"
    b_controls = html.Div([
        dbc.Row([
            dbc.Col(dcc.Dropdown(id=f"{b}:expiry",
                                 options=[{"label":x,"value":x} for x in ["W1","W2","M1","M2","Q1"]],
                                 value="M1", persistence=True), lg=2),
            dbc.Col(dcc.Dropdown(id=f"{b}:delta",
                                 options=[{"label":l,"value":l} for l in ["±10d","±15d","±25d","±35d","50d"]],
                                 value="±25d", persistence=True), lg=2),
            dbc.Col(dcc.Dropdown(id=f"{b}:tenor",
                                 options=[{"label":t,"value":t} for t in ["1W","1M","3M","6M"]],
                                 value="1M", persistence=True), lg=2),
            dbc.Col(dcc.Slider(id=f"{b}:look", min=20, max=260, step=5, value=60,
                               updatemode="mouseup", persistence=True), lg=4),
            dbc.Col(dcc.Dropdown(id=f"{b}:mode",
                                 options=[{"label":"percentile","value":"pct"},
                                          {"label":"z‑score","value":"z"}],
                                 value="pct", persistence=True), lg=2),
        ], className="g-2")
    ])
    b_card = PanelCard("25Δ risk reversal", b_controls, ThemedGraph(f"{b}:graph", 380), b)

    # panel c — 25d/50d call skew ratio
    c = "opt:skewc"
    c_controls = html.Div([
        dbc.Row([
            dbc.Col(dcc.Dropdown(id=f"{c}:expiry",
                                 options=[{"label":x,"value":x} for x in ["W1","W2","M1","M2","Q1"]],
                                 value="M1", persistence=True), lg=2),
            dbc.Col(dcc.Dropdown(id=f"{c}:delta",
                                 options=[{"label":l,"value":l} for l in ["±10d","±15d","±25d","±35d","50d"]],
                                 value="±25d", persistence=True), lg=2),
            dbc.Col(dcc.Dropdown(id=f"{c}:tenor",
                                 options=[{"label":t,"value":t} for t in ["1W","1M","3M","6M"]],
                                 value="1M", persistence=True), lg=2),
            dbc.Col(dcc.Dropdown(id=f"{c}:metric",
                                 options=[{"label":"ratio","value":"ratio"},
                                          {"label":"spread","value":"spread"}],
                                 value="ratio", persistence=True), lg=2),
            dbc.Col(dcc.Slider(id=f"{c}:look", min=20, max=260, step=5, value=60,
                               updatemode="mouseup", persistence=True), lg=4),
        ], className="g-2")
    ])
    c_card = PanelCard("25d/50d call skew (ratio/spread)", c_controls, ThemedGraph(f"{c}:graph", 400), c)

    # panel d — skew normalized by atm iv
    d = "opt:skewnorm"
    d_controls = html.Div([
        dbc.Row([
            dbc.Col(dcc.Dropdown(id=f"{d}:expiry",
                                 options=[{"label":x,"value":x} for x in ["W1","W2","M1","M2","Q1"]],
                                 value="M1", persistence=True), lg=2),
            dbc.Col(dcc.Dropdown(id=f"{d}:delta",
                                 options=[{"label":l,"value":l} for l in ["±10d","±15d","±25d","±35d","50d"]],
                                 value="±25d", persistence=True), lg=2),
            dbc.Col(dcc.Dropdown(id=f"{d}:mats",
                                 options=[{"label":t,"value":t} for t in ["1W","1M","3M","6M"]],
                                 value=["1W","1M","3M"], multi=True, persistence=True), lg=6),
            dbc.Col(dcc.Slider(id=f"{d}:look", min=20, max=260, step=5, value=60,
                               updatemode="mouseup", persistence=True), lg=2),
        ], className="g-2")
    ])
    d_card = PanelCard("skew normalized by ATM iv", d_controls, ThemedGraph(f"{d}:graph", 420), d)

    _layout = dbc.Row(
        [
            dbc.Col(global_bar, lg=12),
            dbc.Col(a_card, lg=12),
            dbc.Col(b_card, lg=12),
            dbc.Col(c_card, lg=12),
            dbc.Col(d_card, lg=12),
        ],
        className="g-3",
    )

    return _layout


# Module-level callback functions (defined without decorators)

def update_options_wings(ticker, start_date, end_date, interval, expiry, delta, cpdir, metric, tenors, atmnorm, a_id):
    """Wings cheap/rich callback function"""
    try:
        sel = tenors or ["1W","1M"]
        vols = load_vols_series(ticker=ticker or "SPX", tenors=tuple(sel), start=start_date, end=end_date)

        if not vols or any(v is None or v.empty for v in vols.values()):
            return go.Figure(), utils.hide()["style"], "", dict(style={"display":"block"})

        norm = (atmnorm == ["on"]) if atmnorm is not None else False
        sign = 1 if cpdir == "C-P" else -1

        fig = go.Figure()
        for t in sel:
            df = vols[t]
            cwing = df["iv25c"] - (df["iv50c"] if norm else 0)
            pwing = df["iv25p"] - (df["iv50c"] if norm else 0)

            if metric == "ratio":
                # ratio of wings relative to each other (minus 1 to baseline at 0)
                val = (df["iv25c"] / df["iv25p"]).replace([np.inf, -np.inf], np.nan) - 1.0
                fig.add_scatter(x=df["date"], y=sign*val, mode="lines", name=f"{t} ratio-1")
            else:
                diff = sign * (cwing - pwing)
                # stacked areas with zero baseline
                fig.add_scatter(x=df["date"], y=np.clip(diff, 0, None), mode="lines",
                                name=f"{t} call wing", stackgroup="pos")
                fig.add_scatter(x=df["date"], y=np.clip(diff, None, 0), mode="lines",
                                name=f"{t} put wing", stackgroup="neg")

        fig = apply_theme(fig)
        fig.update_layout(uirevision=f"{a_id}:graph")
        return fig, utils.hide()["style"], "", utils.hide()["style"]

    except NotImplementedError as e:
        return go.Figure(), utils.show_error(str(e))["style"], str(e), utils.hide()["style"]
    except Exception as e:
        return go.Figure(), utils.show_error(f"wings panel error: {e}")["style"], str(e), utils.hide()["style"]


def update_options_rr25(ticker, start_date, end_date, interval, expiry, delta, tenor, look, mode, b_id):
    """25Δ risk reversal callback function"""
    try:
        vols = load_vols_series(ticker=ticker or "SPX", tenors=(tenor,), start=start_date, end=end_date)
        df = vols.get(tenor)
        if df is None or df.empty:
            return go.Figure(), utils.hide()["style"], "", dict(style={"display":"block"})

        rr = df["iv25c"] - df["iv25p"]
        pct = rolling_percentile(rr, int(look or 60))
        z = rolling_zscore(rr, int(look or 60))

        sub = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.62, 0.38])
        sub.add_trace(go.Scatter(x=df["date"], y=rr, name="rr25", mode="lines"), row=1, col=1)
        if mode == "pct":
            sub.add_trace(go.Scatter(x=df["date"], y=pct, name="percentile", mode="lines"), row=2, col=1)
        else:
            sub.add_trace(go.Scatter(x=df["date"], y=z, name="z-score", mode="lines"), row=2, col=1)

        fig = apply_theme(sub)
        fig.update_layout(uirevision=f"{b_id}:graph")
        return fig, utils.hide()["style"], "", utils.hide()["style"]

    except NotImplementedError as e:
        return go.Figure(), utils.show_error(str(e))["style"], str(e), utils.hide()["style"]
    except Exception as e:
        return go.Figure(), utils.show_error(f"rr25 panel error: {e}")["style"], str(e), utils.hide()["style"]


def update_options_skewc(ticker, start_date, end_date, interval, expiry, delta, tenor, metric, look, c_id):
    """25d/50d call skew callback function"""
    try:
        vols = load_vols_series(ticker=ticker or "SPX", tenors=(tenor,), start=start_date, end=end_date)
        df = vols.get(tenor)
        if df is None or df.empty:
            return go.Figure(), utils.hide()["style"], "", dict(style={"display":"block"})

        ratio = df["iv25c"] / df["iv50c"].replace(0, np.nan)
        spread = df["iv25c"] - df["iv50c"]
        series = ratio if metric == "ratio" else spread

        pct = rolling_percentile(series, int(look or 60))
        z = rolling_zscore(series, int(look or 60))

        sub = make_subplots(rows=3, cols=1, shared_xaxes=True, row_heights=[0.5, 0.25, 0.25])
        sub.add_trace(go.Scatter(x=df["date"], y=series, name=f"{metric}"), row=1, col=1)

        base = 1.0 if metric == "ratio" else 0.0
        sub.add_hline(y=base, line_dash="dot", row=1, col=1)

        sub.add_trace(go.Scatter(x=df["date"], y=pct, name="percentile"), row=2, col=1)
        sub.add_trace(go.Scatter(x=df["date"], y=z, name="z-score"), row=3, col=1)

        fig = apply_theme(sub)
        fig.update_layout(uirevision=f"{c_id}:graph")
        return fig, utils.hide()["style"], "", utils.hide()["style"]

    except NotImplementedError as e:
        return go.Figure(), utils.show_error(str(e))["style"], str(e), utils.hide()["style"]
    except Exception as e:
        return go.Figure(), utils.show_error(f"skew panel error: {e}")["style"], str(e), utils.hide()["style"]


def update_options_skewnorm(ticker, start_date, end_date, interval, expiry, delta, mats, look, d_id):
    """Skew normalized by ATM callback function"""
    try:
        mats = mats or ["1W","1M","3M"]
        vols = load_vols_series(ticker=ticker or "SPX", tenors=tuple(mats), start=start_date, end=end_date)

        if not vols or any(v is None or v.empty for v in (vols.get(m) for m in mats)):
            return go.Figure(), utils.hide()["style"], "", dict(style={"display":"block"})

        sub = make_subplots(rows=3, cols=1, shared_xaxes=True, row_heights=[0.5, 0.25, 0.25])
        ref = None

        for t in mats:
            df = vols[t]
            skew = (df["iv25c"] - df["iv25p"])
            skew_norm = skew / df["iv50c"].replace(0, np.nan)
            sub.add_trace(go.Scatter(x=df["date"], y=skew_norm, name=f"{t}"), row=1, col=1)
            ref = skew_norm if ref is None else (ref + skew_norm)

        ref = ref / max(len(mats), 1)
        pct = rolling_percentile(ref, int(look or 60))
        z = rolling_zscore(ref, int(look or 60))

        base_dates = vols[mats[0]]["date"]
        sub.add_trace(go.Scatter(x=base_dates, y=pct, name="percentile"), row=2, col=1)
        sub.add_trace(go.Scatter(x=base_dates, y=z, name="z-score"), row=3, col=1)

        fig = apply_theme(sub)
        fig.update_layout(uirevision=f"{d_id}:graph")
        return fig, utils.hide()["style"], "", utils.hide()["style"]

    except NotImplementedError as e:
        return go.Figure(), utils.show_error(str(e))["style"], str(e), utils.hide()["style"]
    except Exception as e:
        return go.Figure(), utils.show_error(f"skew‑norm panel error: {e}")["style"], str(e), utils.hide()["style"]


def register_callbacks(app, g, a, b, c, d):
    """Register all Options Structure callbacks with the app instance"""
    
    # Wings cheap/rich callback
    @app.callback(
        Output(f"{a}:graph","figure"),
        Output(f"{a}:error","style"),
        Output(f"{a}:error","children"),
        Output(f"{a}:empty","style"),
        Input(f"{g}:ticker","value"),
        Input(f"{g}:dates","start_date"),
        Input(f"{g}:dates","end_date"),
        Input(f"{g}:interval","value"),
        Input(f"{a}:expiry","value"),
        Input(f"{a}:delta","value"),
        Input(f"{a}:cpdir","value"),
        Input(f"{a}:metric","value"),
        Input(f"{a}:tenors","value"),
        Input(f"{a}:atmnorm","value"),
    )
    def update_a_wrapper(ticker, start_date, end_date, interval, expiry, delta, cpdir, metric, tenors, atmnorm):
        return update_options_wings(ticker, start_date, end_date, interval, expiry, delta, cpdir, metric, tenors, atmnorm, a)

    # 25Δ risk reversal callback
    @app.callback(
        Output(f"{b}:graph","figure"),
        Output(f"{b}:error","style"),
        Output(f"{b}:error","children"),
        Output(f"{b}:empty","style"),
        Input(f"{g}:ticker","value"),
        Input(f"{g}:dates","start_date"),
        Input(f"{g}:dates","end_date"),
        Input(f"{g}:interval","value"),
        Input(f"{b}:expiry","value"),
        Input(f"{b}:delta","value"),
        Input(f"{b}:tenor","value"),
        Input(f"{b}:look","value"),
        Input(f"{b}:mode","value"),
    )
    def update_b_wrapper(ticker, start_date, end_date, interval, expiry, delta, tenor, look, mode):
        return update_options_rr25(ticker, start_date, end_date, interval, expiry, delta, tenor, look, mode, b)

    # 25d/50d call skew callback
    @app.callback(
        Output(f"{c}:graph","figure"),
        Output(f"{c}:error","style"),
        Output(f"{c}:error","children"),
        Output(f"{c}:empty","style"),
        Input(f"{g}:ticker","value"),
        Input(f"{g}:dates","start_date"),
        Input(f"{g}:dates","end_date"),
        Input(f"{g}:interval","value"),
        Input(f"{c}:expiry","value"),
        Input(f"{c}:delta","value"),
        Input(f"{c}:tenor","value"),
        Input(f"{c}:metric","value"),
        Input(f"{c}:look","value"),
    )
    def update_c_wrapper(ticker, start_date, end_date, interval, expiry, delta, tenor, metric, look):
        return update_options_skewc(ticker, start_date, end_date, interval, expiry, delta, tenor, metric, look, c)

    # Skew normalized by ATM callback
    @app.callback(
        Output(f"{d}:graph","figure"),
        Output(f"{d}:error","style"),
        Output(f"{d}:error","children"),
        Output(f"{d}:empty","style"),
        Input(f"{g}:ticker","value"),
        Input(f"{g}:dates","start_date"),
        Input(f"{g}:dates","end_date"),
        Input(f"{g}:interval","value"),
        Input(f"{d}:expiry","value"),
        Input(f"{d}:delta","value"),
        Input(f"{d}:mats","value"),
        Input(f"{d}:look","value"),
    )
    def update_d_wrapper(ticker, start_date, end_date, interval, expiry, delta, mats, look):
        return update_options_skewnorm(ticker, start_date, end_date, interval, expiry, delta, mats, look, d)