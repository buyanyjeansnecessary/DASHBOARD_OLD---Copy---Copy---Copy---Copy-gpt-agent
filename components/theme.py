from typing import Dict
import plotly.graph_objects as go

BG = "#0b0b0c"
PANEL_BG = "#121214"
GRID_RGBA = "rgba(255,255,255,0.25)"
FONT = "PT Mono, ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', 'Courier New', monospace"

PALETTE = {
    "teal": "#41ead4",
    "magenta": "#ff2e88",
    "ice": "#a9c7ff",
    "amber": "#ffbf69",
    "cyan": "#00e5ff",
    "orange": "#ff9f1c",
    "green": "#2ec4b6",
    "red": "#ff3366",
}

# letters (titles/labels/legend) stay ~12–14; numbers (ticks) are smaller as requested
BASE_LAYOUT = dict(
    paper_bgcolor=PANEL_BG,
    plot_bgcolor=PANEL_BG,
    font=dict(family=FONT, size=12, color="#e7e7ea"),  # letters baseline
    margin=dict(l=40, r=20, t=40, b=40),
    legend=dict(orientation="h", x=0.0, y=1.05, font=dict(size=12)),
    hoverlabel=dict(font=dict(size=12, family=FONT)),
    xaxis=dict(
        gridcolor=GRID_RGBA,
        zerolinecolor=GRID_RGBA,
        tickfont=dict(size=11),   # numbers smaller
        showspikes=True,
        spikemode="across",
        spikedash="dot",
        spikesnap="cursor",
    ),
    yaxis=dict(
        gridcolor=GRID_RGBA,
        zerolinecolor=GRID_RGBA,
        tickfont=dict(size=11),   # numbers smaller
        showspikes=True,
        spikemode="across",
        spikedash="dot",
        spikesnap="cursor",
    ),
    dragmode="pan",
    hovermode="x",
)

def apply_theme(fig: go.Figure, overrides: Dict = None) -> go.Figure:
    fig.update_layout(**BASE_LAYOUT)
    if overrides:
        fig.update_layout(**overrides)
    return fig
