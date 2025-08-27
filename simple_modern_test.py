import dash
from dash import html, dcc
import dash_bootstrap_components as dbc
import dash_dynamic_grid_layout as dgl
import subprocess
import sys
import os
import time

app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])

app.layout = html.Div([
    html.H1("Simple Modern Drag Test - Port 8084"),
    html.P("Testing with dash-dynamic-grid-layout (simplified):"),
    
    dgl.DashGridLayout(
        id='grid-layout',
        children=[
            dgl.DraggableWrapper(
                children=[
                    html.Div('Drag me!', style={
                        'height': '100%', 
                        'display': 'flex', 
                        'alignItems': 'center', 
                        'justifyContent': 'center', 
                        'border': '1px solid #ddd', 
                        'borderRadius': '5px',
                        'backgroundColor': 'white',
                        'padding': '20px'
                    })
                ],
                handleText='Move'
            )
        ],
        rowHeight=150,
        cols={'lg': 12, 'md': 10, 'sm': 6, 'xs': 4, 'xxs': 2},
        style={'height': '600px'},
    ),
    
    html.Hr(),
    html.P("🎯 TRY: Drag the panel around!")
])

if __name__ == '__main__':
    # Use the EXACT same method as your working dashboard
    if len(sys.argv) > 1 and sys.argv[1] == "--server":
        # This is the server process
        print("=== SIMPLE MODERN DRAG TEST SERVER RUNNING ===")
        print("URL: http://127.0.0.1:8084")
        app.run(debug=False, host='127.0.0.1', port=8084, use_reloader=False)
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
        
        print("Simple modern drag test started at http://127.0.0.1:8084/")
        print("Server is now running independently in the background.")
