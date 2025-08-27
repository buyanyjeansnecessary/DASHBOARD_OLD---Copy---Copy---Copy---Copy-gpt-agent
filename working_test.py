import dash
from dash import html

app = dash.Dash(__name__)

app.layout = html.Div([
    html.H1("Working Test"),
    html.P("This should actually work")
])

if __name__ == '__main__':
    print("Starting on port 8080")
    app.run(debug=False, host='127.0.0.1', port=8080, use_reloader=False)
