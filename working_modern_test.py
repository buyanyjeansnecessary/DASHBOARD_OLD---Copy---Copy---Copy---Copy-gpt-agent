import dash
from dash import html
import dash_bootstrap_components as dbc
import dash_dynamic_grid_layout as dgl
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
    html.H1("Working Modern Test - Port 8085"),
    html.P("Testing with dash-dynamic-grid-layout (correct API):"),
    
    # Use only allowed parameters
    dgl.DashGridLayout(
        id='grid-layout',
        cols={'lg': 12, 'md': 10, 'sm': 6, 'xs': 4, 'xxs': 2},
        style={'height': '600px', 'border': '2px solid red'},
    ),
    
    # Show the panel separately for now
    test_card,
    
    html.Hr(),
    html.P("🎯 This shows the panel - need to figure out how to integrate with grid")
])

if __name__ == '__main__':
    # Use the EXACT same method as your working dashboard
    if len(sys.argv) > 1 and sys.argv[1] == "--server":
        # This is the server process
        print("=== WORKING MODERN TEST SERVER RUNNING ===")
        print("URL: http://127.0.0.1:8085")
        app.run(debug=False, host='127.0.0.1', port=8085, use_reloader=False)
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
        
        print("Working modern test started at http://127.0.0.1:8085/")
        print("Server is now running independently in the background.")
