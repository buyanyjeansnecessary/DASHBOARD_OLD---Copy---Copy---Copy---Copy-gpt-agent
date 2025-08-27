from dash import dcc, html
import plotly.graph_objects as go
from components.theme import apply_theme

def ThemedGraph(graph_id: str, height: int = 360):
    fig = go.Figure()
    fig = apply_theme(fig)
    fig.update_layout(uirevision=graph_id, dragmode="pan", title=None)
    config = dict(
        responsive=True, displaylogo=False, scrollZoom=True,
        toImageButtonOptions=dict(format="png", filename=graph_id, height=height, scale=2),
        modeBarButtonsToRemove=["lasso2d"],
    )
    return html.Div([dcc.Graph(id=graph_id, figure=fig, config=config, style={"height": f"{height}px"})], className="graph-wrap")
