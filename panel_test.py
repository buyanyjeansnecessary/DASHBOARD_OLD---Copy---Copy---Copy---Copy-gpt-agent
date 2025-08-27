import dash
from dash import html
import dash_bootstrap_components as dbc
import dash_drag_grid

app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])

# Create a simple card that mimics your panel structure
test_card = dbc.Card([
    dbc.CardHeader("Gamma Exposure (Test Panel)"),
    dbc.CardBody([
        html.P("This simulates your dashboard panel"),
        html.Div("Chart would go here", style={"height": "200px", "border": "1px dashed #ccc", "text-align": "center", "line-height": "200px"})
    ])
], style={"height": "300px"})

app.layout = dbc.Container([
    html.H1("Panel Test - Port 8081"),
    html.P("DRAGGABLE AND RESIZABLE PANEL:"),
    
    dash_drag_grid.ResponsiveGridLayout(
        children=[test_card],
        layouts={'lg': [{'i': 'panel', 'x': 0, 'y': 0, 'w': 6, 'h': 4}]},
        gridCols=12,
        isDraggable=True,
        isResizable=True,
    ),
    
    html.Hr(),
    html.P("🎯 TRY: Drag the panel around and resize it from the bottom-right corner!")
])

if __name__ == '__main__':
    print("=== PANEL TEST SERVER ===")
    print("URL: http://127.0.0.1:8081")
    print("Status: Starting in DEBUG MODE with DRAG/RESIZE...")
    app.run(debug=True, host='127.0.0.1', port=8081)
