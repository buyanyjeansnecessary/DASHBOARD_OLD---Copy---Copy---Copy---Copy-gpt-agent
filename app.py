from dash import Dash, html, dcc, Input, Output
import dash_bootstrap_components as dbc

from dashboard import spx_flow, options_structure, odte
from components.theme import BG
from callback_registry import register_all_dashboard_callbacks

app = Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP],
           suppress_callback_exceptions=True)
app.title = "quant dashboards"

# Register all dashboard callbacks during app initialization
register_all_dashboard_callbacks(app)

app.layout = dbc.Container(
    [
        html.Link(rel="stylesheet", href="/assets/custom.css"),
        dcc.Tabs(
            id="tabs", value="spx",
            children=[
                dcc.Tab(label="SPX Flow", value="spx"),
                dcc.Tab(label="Options Structure", value="opt"),
                dcc.Tab(label="0DTE", value="odte"),
            ],
        ),
        html.Div(id="page"),
    ],
    fluid=True,
    style={"backgroundColor": BG, "minHeight": "100vh", "padding": "16px"},
)

@app.callback(Output("page", "children"), Input("tabs", "value"))
def render_page(tab):
    if tab == "spx":
        return spx_flow.layout()
    if tab == "opt":
        return options_structure.layout()
    if tab == "odte":
        return odte.layout()
    return html.Div("no page")

if __name__ == "__main__":
    import subprocess
    import sys
    import os
    import webbrowser
    import time
    
    # Start dashboard in separate process
    if len(sys.argv) > 1 and sys.argv[1] == "--server":
        # This is the server process
        app.run(debug=False, host='127.0.0.1', port=8050, use_reloader=False)
    else:
        # This is the main process - start server in background with proper detachment
        server_cmd = [sys.executable, __file__, "--server"]
        
        # Create a detached process on Windows
        if os.name == 'nt':  # Windows
            # Use CREATE_NEW_PROCESS_GROUP and DETACHED_PROCESS to fully detach
            import subprocess
            DETACHED_PROCESS = 0x00000008
            CREATE_NEW_PROCESS_GROUP = 0x00000200
            subprocess.Popen(
                server_cmd, 
                stdout=subprocess.DEVNULL, 
                stderr=subprocess.DEVNULL,
                creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
            )
        else:  # Unix/Linux/Mac
            # Use nohup-style detachment
            subprocess.Popen(
                server_cmd, 
                stdout=subprocess.DEVNULL, 
                stderr=subprocess.DEVNULL,
                start_new_session=True
            )
        
        # Wait a moment for server to start
        time.sleep(3)
        
        # Open browser
        webbrowser.open('http://127.0.0.1:8050/')
        
        print("Dashboard started at http://127.0.0.1:8050/")
        print("Server is now running independently in the background.")
        print("To stop the server, use Task Manager or run: taskkill /f /im python.exe")

