import dash
from dash import html

app = dash.Dash(__name__)

app.layout = html.Div([
    html.H1("Basic Test"),
    html.P("If you see this, the server is working")
])

if __name__ == '__main__':
    print("Starting basic test on port 8080")
    app.run(debug=False, port=8080)
