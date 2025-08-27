# dashboards/spx_flow.py — cleaned (no mocks), wired to live loaders
from dash import html, dcc, Input, Output
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import numpy as np

from components.cards import PanelCard
from components.controls import full_bar, lean_bar, slider, toggle
from components.graphs import ThemedGraph
from components.theme import apply_theme
from components.loaders import (
    load_price_ohlc,
    load_greeks_daily_aggregates,
    compute_bbp,
)
from components import utils


def layout():
    gctrl = "spx:ctrl"
    controls_global = full_bar(gctrl)

    # panels
    p1 = "spx:price"
    p1_ctrl = lean_bar(
        p1,
        extras=[
            slider("vwap_win", "vwap window", 5, 60, 1, 20, p1),
            slider("sigma", "σ bands", 1, 3, 0.5, 2, p1),
        ],
    )
    p1_card = PanelCard(
        "price (candles) + vwap ±σ",
        p1_ctrl,
        ThemedGraph(f"{p1}:graph", 360),
        p1,
    )

    p2 = "spx:gex"
    p2_ctrl = lean_bar(p2, extras=[toggle("stack", "stack by expiry", False, p2)])
    p2_card = PanelCard(
        "gamma exposure (daily)",
        p2_ctrl,
        ThemedGraph(f"{p2}:graph", 300),
        p2,
    )

    p3 = "spx:dex"
    p3_ctrl = lean_bar(
        p3, extras=[slider("smooth", "smoothing (days)", 1, 20, 1, 5, p3)]
    )
    p3_card = PanelCard(
        "delta exposure (daily)",
        p3_ctrl,
        ThemedGraph(f"{p3}:graph", 300),
        p3,
    )

    p4 = "spx:bbp"
    p4_ctrl = lean_bar(
        p4,
        extras=[
            slider("win", "window", 5, 60, 1, 20, p4),
            slider("sig", "σ", 1, 3, 0.5, 2, p4),
        ],
    )
    p4_card = PanelCard(
        "bb% oscillator",
        p4_ctrl,
        ThemedGraph(f"{p4}:graph", 260),
        p4,
    )

    _layout = dbc.Row(
        [
            dbc.Col(controls_global, lg=12),
            dbc.Col(p1_card, lg=12),
            dbc.Col(p2_card, lg=6),
            dbc.Col(p3_card, lg=6),
            dbc.Col(p4_card, lg=12),
        ],
        className="g-3",
    )

    # Note: register_callbacks will be called by callback_registry.py during app initialization
    return _layout


def register_callbacks(app, gctrl, p1, p2, p3, p4):
    # ---------- price + vwap bands ----------
    @app.callback(
        Output(f"{p1}:graph", "figure"),
        Output(f"{p1}:error", "style"),
        Output(f"{p1}:error", "children"),
        Output(f"{p1}:empty", "style"),
        Input(f"{gctrl}:ticker", "value"),
        Input(f"{gctrl}:dates", "start_date"),
        Input(f"{gctrl}:dates", "end_date"),
        Input(f"{gctrl}:interval", "value"),
        Input(f"{p1}:vwap_win", "value"),
        Input(f"{p1}:sigma", "value"),
    )
    def update_p1(ticker, start_date, end_date, interval, vwin, sig):
        try:
            df = load_price_ohlc(
                ticker=ticker or "SPX",
                start=start_date,
                end=end_date,
                interval=interval or "1d",
            )
            if df is None or df.empty:
                # show empty state
                return (
                    go.Figure(),
                    utils.hide()["style"],
                    "",
                    dict(style={"display": "block"}),
                )

            # compute vwap bands client-side if vwap not provided
            if "vwap" in df:
                vwap = df["vwap"].rolling(int(vwin or 20)).mean()
            else:
                vwap = df["close"].rolling(int(vwin or 20), min_periods=1).mean()

            std = df["close"].rolling(int(vwin or 20), min_periods=1).std()
            up = vwap + float(sig or 2) * std
            lo = vwap - float(sig or 2) * std

            fig = go.Figure()
            fig.add_trace(
                go.Candlestick(
                    x=df["date"],
                    open=df["open"],
                    high=df["high"],
                    low=df["low"],
                    close=df["close"],
                    name="price",
                )
            )
            fig.add_scatter(
                x=df["date"], y=vwap, name="vwap", mode="lines", line=dict(dash="dash")
            )
            fig.add_scatter(x=df["date"], y=up, name=f"+{sig}σ", mode="lines")
            fig.add_scatter(x=df["date"], y=lo, name=f"-{sig}σ", mode="lines")

            fig = apply_theme(fig)
            fig.update_layout(uirevision=f"{p1}:graph")
            return fig, utils.hide()["style"], "", utils.hide()["style"]

        except NotImplementedError as e:
            # live loader not wired yet
            return go.Figure(), utils.show_error(str(e))["style"], str(e), utils.hide()[
                "style"
            ]
        except Exception as e:
            return (
                go.Figure(),
                utils.show_error(f"price panel error: {e}")["style"],
                str(e),
                utils.hide()["style"],
            )

    # ---------- gamma exposure ----------
    @app.callback(
        Output(f"{p2}:graph", "figure"),
        Output(f"{p2}:error", "style"),
        Output(f"{p2}:error", "children"),
        Output(f"{p2}:empty", "style"),
        Input(f"{gctrl}:ticker", "value"),
        Input(f"{gctrl}:dates", "start_date"),
        Input(f"{gctrl}:dates", "end_date"),
        Input(f"{gctrl}:interval", "value"),
        Input(f"{p2}:stack", "value"),
    )
    def update_p2(ticker, start_date, end_date, interval, stack_value):
        try:
            gex_df, _, expiries = load_greeks_daily_aggregates(
                ticker=ticker or "SPX", start=start_date, end=end_date
            )
            if gex_df is None or gex_df.empty:
                return (
                    go.Figure(),
                    utils.hide()["style"],
                    "",
                    dict(style={"display": "block"}),
                )

            fig = go.Figure()
            stack = (stack_value == ["on"]) if stack_value is not None else False

            if stack:
                base = np.zeros(len(gex_df))
                for e in expiries:
                    fig.add_bar(
                        x=gex_df["date"],
                        y=gex_df[e],
                        name=e,
                        offsetgroup=0,
                        base=base,
                    )
                    base = base + gex_df[e].values
                fig.update_layout(barmode="relative")
            else:
                fig.add_bar(x=gex_df["date"], y=gex_df["total"], name="total")

            fig.add_scatter(
                x=gex_df["date"],
                y=gex_df["total"].rolling(10, min_periods=1).mean(),
                name="roll mean",
                mode="lines",
            )

            fig = apply_theme(fig)
            fig.update_layout(uirevision=f"{p2}:graph")
            return fig, utils.hide()["style"], "", utils.hide()["style"]

        except NotImplementedError as e:
            return go.Figure(), utils.show_error(str(e))["style"], str(e), utils.hide()[
                "style"
            ]
        except Exception as e:
            return (
                go.Figure(),
                utils.show_error(f"gex panel error: {e}")["style"],
                str(e),
                utils.hide()["style"],
            )

    # ---------- delta exposure ----------
    @app.callback(
        Output(f"{p3}:graph", "figure"),
        Output(f"{p3}:error", "style"),
        Output(f"{p3}:error", "children"),
        Output(f"{p3}:empty", "style"),
        Input(f"{gctrl}:ticker", "value"),
        Input(f"{gctrl}:dates", "start_date"),
        Input(f"{gctrl}:dates", "end_date"),
        Input(f"{gctrl}:interval", "value"),
        Input(f"{p3}:smooth", "value"),
    )
    def update_p3(ticker, start_date, end_date, interval, sm):
        try:
            _, dex_df, _ = load_greeks_daily_aggregates(
                ticker=ticker or "SPX", start=start_date, end=end_date
            )
            if dex_df is None or dex_df.empty:
                return (
                    go.Figure(),
                    utils.hide()["style"],
                    "",
                    dict(style={"display": "block"}),
                )

            fig = go.Figure()
            series = (
                dex_df["total"]
                if sm in [None, 1]
                else dex_df["total"].rolling(int(sm), min_periods=1).mean()
            )

            fig.add_bar(x=dex_df["date"], y=series, name="dex")
            fig.add_scatter(
                x=dex_df["date"],
                y=series.rolling(10, min_periods=1).mean(),
                name="roll mean",
                mode="lines",
            )

            fig = apply_theme(fig)
            fig.update_layout(uirevision=f"{p3}:graph")
            return fig, utils.hide()["style"], "", utils.hide()["style"]

        except NotImplementedError as e:
            return go.Figure(), utils.show_error(str(e))["style"], str(e), utils.hide()[
                "style"
            ]
        except Exception as e:
            return (
                go.Figure(),
                utils.show_error(f"dex panel error: {e}")["style"],
                str(e),
                utils.hide()["style"],
            )

    # ---------- bb% oscillator ----------
    @app.callback(
        Output(f"{p4}:graph", "figure"),
        Output(f"{p4}:error", "style"),
        Output(f"{p4}:error", "children"),
        Output(f"{p4}:empty", "style"),
        Input(f"{gctrl}:ticker", "value"),
        Input(f"{gctrl}:dates", "start_date"),
        Input(f"{gctrl}:dates", "end_date"),
        Input(f"{gctrl}:interval", "value"),
        Input(f"{p4}:win", "value"),
        Input(f"{p4}:sig", "value"),
    )
    def update_p4(ticker, start_date, end_date, interval, win, sig):
        try:
            # we only need 'close' & 'date' for bb%
            px = load_price_ohlc(
                ticker=ticker or "SPX",
                start=start_date,
                end=end_date,
                interval=interval or "1d",
            )
            if px is None or px.empty:
                return (
                    go.Figure(),
                    utils.hide()["style"],
                    "",
                    dict(style={"display": "block"}),
                )

            bb = compute_bbp(px["close"], int(win or 20), float(sig or 2))
            fig = go.Figure()
            fig.add_scatter(
                x=px["date"], y=bb["bbp"], name="bb% [-1..1]", mode="lines"
            )
            fig.add_hline(y=0.8, line_dash="dot")
            fig.add_hline(y=-0.8, line_dash="dot")

            fig = apply_theme(fig)
            fig.update_layout(uirevision=f"{p4}:graph")
            return fig, utils.hide()["style"], "", utils.hide()["style"]

        except NotImplementedError as e:
            return go.Figure(), utils.show_error(str(e))["style"], str(e), utils.hide()[
                "style"
            ]
        except Exception as e:
            return (
                go.Figure(),
                utils.show_error(f"bb% panel error: {e}")["style"],
                str(e),
                utils.hide()["style"],
            )
