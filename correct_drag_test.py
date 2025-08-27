

import dash
from dash import html
import dash_bootstrap_components as dbc
import dash_drag_grid
import subprocess
import sys
import os
import time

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
    html.H1("Correct Drag Test - Port 8086"),
    html.P("Testing with dash_drag_grid (correct API):"),
    
    dash_drag_grid.ResponsiveGridLayout(
        children=[
            dash_drag_grid.DashboardItemResponsive(
                children=[test_card],
                # Remove i, x, y, w, h from here - they go in layouts
            )
        ],
        layouts={'lg': [{'i': 'panel1', 'x': 0, 'y': 0, 'w': 6, 'h': 4}]},
        gridCols=12,
        isDraggable=True,
        isResizable=True,
    ),
    
    html.Hr(),
    html.P("🎯 TRY: Drag the panel around and resize it!")
])

if __name__ == '__main__':
    # Use the EXACT same method as your working dashboard
    if len(sys.argv) > 1 and sys.argv[1] == "--server":
        # This is the server process
        print("=== CORRECT DRAG TEST SERVER RUNNING ===")
        print("URL: http://127.0.0.1:8086")
        app.run(debug=False, host='127.0.0.1', port=8086, use_reloader=False)
    else:
        # This is the main process - start server in background with proper detachment
        server_cmd = [sys.executable, __file__, "--server"]
        
        # Create a detached process on Windows (EXACTLY like your dashboard)
        if os.name == 'nt':  # Windows
            DETACHED_PROCESS = 0x00000008
            CREATE_NEW_PROCESS_GROUP = 0x00000200
            subprocess.Popen(
                server_cmd, 
                stdout=subprocess.DEVNULL, 
                stderr=subprocess.DEVNULL,
                creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
            )
        
        # Wait a moment for server to start
        time.sleep(3)
        
        print("Correct drag test started at http://127.0.0.1:8086/")
        print("Server is now running independently in the background.")
