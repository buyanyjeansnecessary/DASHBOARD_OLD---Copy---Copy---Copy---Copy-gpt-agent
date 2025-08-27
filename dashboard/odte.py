# dashboards/odte.py
from dash import html, dcc, Input, Output
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import numpy as np

from components.cards import PanelCard
from components.controls import full_bar, slider, toggle
from components.graphs import ThemedGraph
from components.theme import apply_theme
from components import utils

# 🔴 LIVE LOADERS ONLY — implement these in components/loaders.py
from components.loaders import (
    load_odte_by_strike,
    load_odte_intraday_series,
    load_odte_flow_tod_z,   # exact ToD z-score of 0DTE flow (calls+puts)
    load_polr_field,        # returns (S_vals, T_vals, P_norm)
)

def layout():
    g = "odte:global"

    # global controls (as spec): ticker • expiry • delta band • date range • interval
    global_bar = full_bar(g, extras=[])

    # panel 1 — gex & volume by strike
    p1 = "odte:bystrike"
    controls_p1 = html.Div([
        slider("strike_minmax", "strike window (± from spot)", 5, 30, 1, 12, p1),
        toggle("normvol", "normalize volume overlay", True, p1),
        toggle("stackside", "stack by side", False, p1),
    ])
    card_p1 = PanelCard("gex & volume by strike (0dte)",
                        controls_p1,
                        ThemedGraph(f"{p1}:graph", height=360), p1)

    # panel 2 — spot + cumulative call/put vol + ±gex strikes
    p2 = "odte:timeline"
    controls_p2 = html.Div([
        toggle("norm", "normalize vols", True, p2),
        toggle("smooth", "smoothing on", False, p2),
    ])
    card_p2 = PanelCard("spot + cumulative call/put vol + ±gex strikes",
                        controls_p2,
                        ThemedGraph(f"{p2}:graph", height=320), p2)

    # panel 3 — options flow oscillator (time-of-day z)
    p3 = "odte:osc"
    controls_p3 = html.Div([
        slider("lookback", "lookback sessions (D)", 10, 40, 1, 20, p3),
        toggle("spot_overlay", "spot overlay", True, p3),
    ])
    card_p3 = PanelCard("options flow oscillator (tod z)", controls_p3,
                        ThemedGraph(f"{p3}:graph", height=320), p3)

    # panel 4 — POLR heatmap
    p4 = "odte:polr"
    controls_p4 = html.Div([
        slider("kappa", "κ (dσ/dlnS)", 0.0, 2.0, 0.05, 0.8, p4),
        toggle("incl_charm", "include charm", True, p4),
        slider("span", "price span (±)", 5, 30, 1, 10, p4),
    ])
    card_p4 = PanelCard("gamma+vanna+charm — hedge‑pressure map (polr)",
                        controls_p4,
                        ThemedGraph(f"{p4}:graph", height=360), p4)

    grid = dbc.Row([
        dbc.Col(global_bar, lg=12),
        dbc.Col(card_p1, lg=6),
        dbc.Col(card_p2, lg=6),
        dbc.Col(card_p3, lg=6),
        dbc.Col(card_p4, lg=6),
    ], className="g-3")

    # Note: register_callbacks will be called by callback_registry.py during app initialization
    return grid

def register_callbacks(app, g, p1, p2, p3, p4):

    # ---------- panel 1: gex & volume by strike ----------
    @app.callback(
        Output(f"{p1}:graph", "figure"),
        Output(f"{p1}:error", "style"), Output(f"{p1}:error", "children"),
        Output(f"{p1}:empty", "style"),
        Input(f"{g}:ticker", "value"),
        Input(f"{g}:expiry", "value"),
        Input(f"{g}:delta", "value"),
        Input(f"{g}:dates", "start_date"), Input(f"{g}:dates", "end_date"),
        Input(f"{g}:interval", "value"),
        Input(f"{p1}:strike_minmax", "value"),
        Input(f"{p1}:normvol", "value"),
        Input(f"{p1}:stackside", "value"),
    )
    def _p1(ticker, expiry, delta_band, dstart, dend, interval, strike_span, normvol, stackside):
        try:
            df = load_odte_by_strike(
                ticker=ticker or "SPX",
                session_date=(dstart or dend),
                expiry=expiry,
                delta_band=delta_band,
                strike_min=None, strike_max=None,  # loader may honor span; we also slice visually
            )
            if df is None or df.empty:
                return go.Figure(), utils.hide()["style"], "", dict(style={"display":"block"})
            # slice by ±span around spot if strikes present
            mid = float(df["spot"].iloc[0])
            lo, hi = mid - float(strike_span), mid + float(strike_span)
            df = df[(df["strike"]>=lo) & (df["strike"]<=hi)].sort_values("strike")

            fig = go.Figure()
            fig.add_bar(y=df["strike"], x=df["gex_put"]/1e6, orientation="h",
                        name="put gex ($M)", marker_color="#ff3366")
            fig.add_bar(y=df["strike"], x=df["gex_call"]/1e6, orientation="h",
                        name="call gex ($M)", marker_color="#2ec4b6")

            if normvol == ["on"] and "vol_put" in df and "vol_call" in df:
                scale = max(1e-9, float(np.nanmax(np.abs(df[["gex_put","gex_call"]].values)))/1e6) * 0.5
                vL = - (df["vol_put"]/1e6) / max(1e-9, (df["vol_put"]/1e6).max()) * scale
                vR =   (df["vol_call"]/1e6) / max(1e-9, (df["vol_call"]/1e6).max()) * scale
                fig.add_scatter(x=vL, y=df["strike"], mode="lines", name="put vol (norm)",
                                line=dict(width=2, color="#f6d55c"))
                fig.add_scatter(x=vR, y=df["strike"], mode="lines", name="call vol (norm)",
                                line=dict(width=2, color="#00b8d9"))

            fig.add_vline(x=0, line=dict(color="rgba(255,255,255,0.6)", dash="dash", width=1))
            fig.add_hline(y=mid, line=dict(color="rgba(255,255,255,0.6)", dash="dot", width=1.1))
            fig.update_layout(barmode="relative", yaxis_title="strike", xaxis_title="gex ($M)")
            fig = apply_theme(fig); fig.update_layout(uirevision=f"{p1}:graph")
            return fig, utils.hide()["style"], "", utils.hide()["style"]

        except NotImplementedError as e:
            return go.Figure(), utils.show_error(str(e))["style"], str(e), utils.hide()["style"]
        except Exception as e:
            return go.Figure(), utils.show_error(f"by-strike error: {e}")["style"], str(e), utils.hide()["style"]

    # ---------- panel 2: timeline ----------
    @app.callback(
        Output(f"{p2}:graph", "figure"),
        Output(f"{p2}:error", "style"), Output(f"{p2}:error", "children"),
        Output(f"{p2}:empty", "style"),
        Input(f"{g}:ticker", "value"),
        Input(f"{g}:expiry", "value"),
        Input(f"{g}:delta", "value"),
        Input(f"{g}:dates", "start_date"), Input(f"{g}:dates", "end_date"),
        Input(f"{g}:interval", "value"),
        Input(f"{p2}:norm", "value"), Input(f"{p2}:smooth", "value"),
    )
    def _p2(ticker, expiry, delta_band, dstart, dend, interval, norm, smooth):
        try:
            df = load_odte_intraday_series(
                ticker=ticker or "SPX",
                session_date=(dstart or dend),
                interval=interval or "1m",
            )
            if df is None or df.empty:
                return go.Figure(), utils.hide()["style"], "", dict(style={"display":"block"})

            # compute cumulative + normalize on the fly (dashboard side)
            for col in ["call_vol","put_vol"]:
                if col not in df:
                    df[col] = np.nan
            df["cum_call_n"] = (df["call_vol"].cumsum() - df["call_vol"].cumsum().min())
            denom_c = max(1e-9, df["cum_call_n"].max() - df["cum_call_n"].min())
            df["cum_call_n"] = df["cum_call_n"] / denom_c

            df["cum_put_n"] = (df["put_vol"].cumsum() - df["put_vol"].cumsum().min())
            denom_p = max(1e-9, df["cum_put_n"].max() - df["cum_put_n"].min())
            df["cum_put_n"] = df["cum_put_n"] / denom_p

            # scaled ±gex strike lines for the right axis (optional if present)
            smean = float(df["spot"].mean())
            if "gpos_strike" in df:
                df["gpos_scaled"] = (df["gpos_strike"]-smean)/10.0 + 0.8
            else:
                df["gpos_scaled"] = np.nan
            if "gneg_strike" in df:
                df["gneg_scaled"] = (df["gneg_strike"]-smean)/10.0 + 0.2
            else:
                df["gneg_scaled"] = np.nan

            fig = go.Figure()
            fig.add_scatter(x=df["t"], y=df["spot"], mode="lines", name="spot",
                            line=dict(width=1.8, color="rgba(231,231,234,1)"), yaxis="y")
            fig.add_scatter(x=df["t"], y=df["cum_call_n"], mode="lines", name="call vol (norm)",
                            line=dict(width=1.6, color="#2ec4b6"), yaxis="y2")
            fig.add_scatter(x=df["t"], y=df["cum_put_n"], mode="lines", name="put vol (norm)",
                            line=dict(width=1.6, color="#ff3366"), yaxis="y2")
            if np.isfinite(df["gpos_scaled"]).any():
                fig.add_scatter(x=df["t"], y=df["gpos_scaled"], mode="lines",
                                name="+gex strike (scaled)", line=dict(width=1.4, color="#00e5ff", dash="dot"), yaxis="y2")
            if np.isfinite(df["gneg_scaled"]).any():
                fig.add_scatter(x=df["t"], y=df["gneg_scaled"], mode="lines",
                                name="-gex strike (scaled)", line=dict(width=1.4, color="#a9c7ff", dash="dot"), yaxis="y2")

            fig.update_layout(
                xaxis=dict(domain=[0.0, 1.0]),
                yaxis=dict(title="spot", anchor="x", overlaying="y2"),
                yaxis2=dict(title="normalized volume / scaled strikes", side="right"),
                legend=dict(x=0.01, y=0.99),
            )
            fig = apply_theme(fig); fig.update_layout(uirevision=f"{p2}:graph")
            return fig, utils.hide()["style"], "", utils.hide()["style"]

        except NotImplementedError as e:
            return go.Figure(), utils.show_error(str(e))["style"], str(e), utils.hide()["style"]
        except Exception as e:
            return go.Figure(), utils.show_error(f"timeline error: {e}")["style"], str(e), utils.hide()["style"]

    # ---------- panel 3: options flow oscillator (ToD z) ----------
    @app.callback(
        Output(f"{p3}:graph", "figure"),
        Output(f"{p3}:error", "style"), Output(f"{p3}:error", "children"),
        Output(f"{p3}:empty", "style"),
        Input(f"{g}:ticker", "value"),
        Input(f"{g}:expiry", "value"),
        Input(f"{g}:delta", "value"),
        Input(f"{g}:dates", "start_date"), Input(f"{g}:dates", "end_date"),
        Input(f"{g}:interval", "value"),
        Input(f"{p3}:lookback", "value"),
        Input(f"{p3}:spot_overlay", "value"),
    )
    def _p3(ticker, expiry, delta_band, dstart, dend, interval, D, show_spot):
        try:
            osc = load_odte_flow_tod_z(
                ticker=ticker or "SPX",
                session_date=(dstart or dend),
                lookback_sessions=int(D or 20),
                metric="contracts",
            )
            if osc is None or osc.empty or "z" not in osc:
                return go.Figure(), utils.hide()["style"], "", dict(style={"display":"block"})

            fig = go.Figure()
            for y, dash in [(2,"dot"),(1,"dot"),(0,"solid"),(-1,"dot"),(-2,"dot")]:
                alpha = 0.25 if y in (1,-1,2,-2) else 0.45
                fig.add_hline(y=y, line=dict(color=f"rgba(255,255,255,{alpha})", dash=dash, width=1))

            fig.add_scatter(x=osc["t"], y=osc["z"], mode="lines",
                            name="options flow (z)", line=dict(width=2.0, color="#ff9f1c"))

            if show_spot == ["on"]:
                # if we have intraday spot, overlay scaled; else skip
                try:
                    df_intra = load_odte_intraday_series(ticker=ticker or "SPX",
                                                         session_date=(dstart or dend),
                                                         interval=interval or "1m")
                    if df_intra is not None and not df_intra.empty and "spot" in df_intra:
                        s = (df_intra["spot"] - df_intra["spot"].mean()) / (df_intra["spot"].std() + 1e-9)
                        s.index = range(len(s))
                        fig.add_scatter(x=list(range(len(s))), y=s, mode="lines",
                                        name="spot (scaled)", line=dict(width=1.4, color="rgba(231,231,234,0.9)"))
                except Exception:
                    pass

            fig.update_layout(yaxis_title="z-score", xaxis_title="time (minutes)",
                              legend=dict(x=0.01, y=0.98))
            fig = apply_theme(fig); fig.update_layout(uirevision=f"{p3}:graph")
            return fig, utils.hide()["style"], "", utils.hide()["style"]

        except NotImplementedError as e:
            return go.Figure(), utils.show_error(str(e))["style"], str(e), utils.hide()["style"]
        except Exception as e:
            return go.Figure(), utils.show_error(f"oscillator error: {e}")["style"], str(e), utils.hide()["style"]

    # ---------- panel 4: polr map ----------
    @app.callback(
        Output(f"{p4}:graph", "figure"),
        Output(f"{p4}:error", "style"), Output(f"{p4}:error", "children"),
        Output(f"{p4}:empty", "style"),
        Input(f"{g}:ticker", "value"),
        Input(f"{g}:expiry", "value"),
        Input(f"{g}:delta", "value"),
        Input(f"{g}:dates", "start_date"), Input(f"{g}:dates", "end_date"),
        Input(f"{g}:interval", "value"),
        Input(f"{p4}:kappa", "value"),
        Input(f"{p4}:incl_charm", "value"),
        Input(f"{p4}:span", "value"),
    )
    def _p4(ticker, expiry, delta_band, dstart, dend, interval, kappa, incl_charm, span):
        try:
            S_vals, T_vals, Pn = load_polr_field(
                ticker=ticker or "SPX",
                session_date=(dstart or dend),
                kappa=float(kappa or 0.8),
                include_charm=incl_charm == ["on"],
                span=float(span or 10.0),
                step=0.5, hours=6.0,
            )
            if S_vals is None or T_vals is None or Pn is None or len(S_vals)==0 or len(T_vals)==0:
                return go.Figure(), utils.hide()["style"], "", dict(style={"display":"block"})

            fig = go.Figure()
            fig.add_trace(go.Heatmap(
                z=Pn, x=S_vals, y=T_vals, colorscale="RdYlGn", zmin=-1, zmax=1,
                colorbar=dict(title="hedge pressure (arb)")
            ))
            # zero-pressure contour via Contour trick
            fig.add_trace(go.Contour(z=Pn, x=S_vals, y=T_vals, showscale=False,
                                     contours=dict(start=0, end=0, size=1e-9, coloring="lines"),
                                     line=dict(color="rgba(245,245,245,0.8)", width=1)))
            # optional path overlay: compute on client side if you want — here we show heat+zero contour
            fig.update_layout(xaxis_title="price (S)", yaxis_title="hours to expiry")
            fig = apply_theme(fig); fig.update_layout(uirevision=f"{p4}:graph")
            return fig, utils.hide()["style"], "", utils.hide()["style"]

        except NotImplementedError as e:
            return go.Figure(), utils.show_error(str(e))["style"], str(e), utils.hide()["style"]
        except Exception as e:
            return go.Figure(), utils.show_error(f"polr error: {e}")["style"], str(e), utils.hide()["style"]

