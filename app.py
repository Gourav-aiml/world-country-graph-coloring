"""
app.py
P3 interactive dashboard for the World Graph Coloring project.

Loads the real 195-country + 7-ocean graph ONCE at startup, then lets the
user pick an algorithm, run it live, see real computed stats, a colored
world map, a structural graph view (countries + oceans), click/search a
country for details, and compare all three algorithms side by side.

SETUP (run these once):
    pip install dash plotly

RUN:
    python app.py
Then open the URL it prints (usually http://127.0.0.1:8050) in a browser.

REQUIRES: data/countries.json must exist (see graph/build_graph.py's
docstring for where to download it from) -- the app will raise a clear
FileNotFoundError on startup if it's missing.
"""

from dash import Dash, html, dcc, Input, Output, State, ctx
import plotly.graph_objects as go

from pipeline import load_everything, run_algorithm, run_all_algorithms, ALGORITHMS
from graph.ocean_data import OCEAN_NODE_IDS, OCEAN_NAMES, OCEAN_COORDS

# ---------------------------------------------------------------
# Load the graph ONCE at startup -- never reloaded per request.
# ---------------------------------------------------------------
DATA = load_everything()
COUNTRY_ADJ = DATA["country_adj"]
FULL_ADJ = DATA["full_adj"]
METADATA = DATA["metadata"]
COUNTRY_REPORT = DATA["country_report"]
OCEAN_REPORT = DATA["ocean_report"]

COUNTRY_CODES = sorted(COUNTRY_ADJ.keys())
COUNTRY_OPTIONS = [{"label": METADATA.get(c, {}).get("name", c), "value": c} for c in COUNTRY_CODES]

# A palette with headroom beyond the expected 4, in case re-running on a
# modified dataset ever needs more color groups than today's result.
PALETTE = ["#065A82", "#1C7293", "#21295C", "#E3B23C", "#8E44AD", "#2E8B57"]

app = Dash(__name__)
app.title = "World Graph Coloring — DAA Project"


def discrete_colorscale(n_colors):
    """Builds a Plotly colorscale that renders each integer z-value 0..n-1
    as a flat, distinct color rather than an interpolated gradient."""
    if n_colors <= 1:
        return [[0, PALETTE[0]], [1, PALETTE[0]]]
    return [[i / (n_colors - 1), PALETTE[i % len(PALETTE)]] for i in range(n_colors)]


# Plotly's built-in base map (used whenever a choropleth doesn't supply its
# own geojson) renders Jammu & Kashmir and Arunachal Pradesh as separate
# "disputed boundary" shapes that do NOT inherit a country's choropleth
# color, regardless of the data we pass in -- this is a known limitation of
# Plotly's default Natural-Earth-derived base layer, not a bug in our logic.
# Since our graph model treats India as a single node, we patch these two
# regions to match India's assigned color with a manual polygon overlay.
# Coordinates are rough bounding boxes (fine at world-map zoom level), not
# precise administrative boundaries.
INDIA_DISPUTED_PATCHES = {
    "Jammu & Kashmir / Ladakh": [
        (36.2, 73.3), (36.2, 80.0), (32.0, 80.0), (32.0, 73.3), (36.2, 73.3),
    ],
    "Arunachal Pradesh": [
        (29.4, 91.6), (29.4, 97.4), (26.6, 97.4), (26.6, 91.6), (29.4, 91.6),
    ],
}


def build_choropleth(coloring):
    locations = list(coloring.keys())
    colors_idx = [coloring[c] for c in locations]
    names = [METADATA.get(c, {}).get("name", c) for c in locations]
    n_colors = (max(colors_idx) + 1) if colors_idx else 1

    fig = go.Figure(go.Choropleth(
        locations=locations,
        z=colors_idx,
        locationmode="ISO-3",
        text=names,
        hovertemplate="%{text}<br>Color group: %{z}<extra></extra>",
        colorscale=discrete_colorscale(n_colors),
        zmin=0, zmax=max(n_colors - 1, 1),
        showscale=False,
        marker_line_color="white",
        marker_line_width=0.4,
    ))

    # Patch the disputed-boundary gap so India renders as one solid color.
    india_color_idx = coloring.get("IND")
    if india_color_idx is not None:
        india_color = PALETTE[india_color_idx % len(PALETTE)]
        india_name = METADATA.get("IND", {}).get("name", "India")
        for region_name, points in INDIA_DISPUTED_PATCHES.items():
            lats = [p[0] for p in points]
            lons = [p[1] for p in points]
            fig.add_trace(go.Scattergeo(
                lat=lats, lon=lons, mode="lines",
                fill="toself", fillcolor=india_color,
                line=dict(width=0.4, color=india_color),
                text=f"{india_name}<br>Color group: {india_color_idx}",
                hovertemplate="%{text}<extra></extra>",
                showlegend=False,
            ))

    fig.update_layout(
        geo=dict(showframe=False, showcoastlines=True, projection_type="natural earth",
                 bgcolor="rgba(0,0,0,0)", landcolor="rgb(235,238,242)"),
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        height=560,
    )
    return fig


def build_graph_view(coloring, show_oceans=True):
    fig = go.Figure()

    # ---- Country-country edges ----
    edge_lat, edge_lon = [], []
    for c, neighbors in COUNTRY_ADJ.items():
        c_lat, c_lon = METADATA.get(c, {"latlng": [0, 0]})["latlng"]
        for n in neighbors:
            if c < n:  # draw each undirected edge exactly once
                n_lat, n_lon = METADATA.get(n, {"latlng": [0, 0]})["latlng"]
                edge_lat += [c_lat, n_lat, None]
                edge_lon += [c_lon, n_lon, None]
    fig.add_trace(go.Scattergeo(
        lat=edge_lat, lon=edge_lon, mode="lines",
        line=dict(width=0.6, color="rgba(150,160,175,0.6)"),
        hoverinfo="skip", showlegend=False,
    ))

    if show_oceans:
        # ---- Country-ocean edges (dotted, since oceans are structural only) ----
        ocean_edge_lat, ocean_edge_lon = [], []
        for c in COUNTRY_ADJ:
            c_lat, c_lon = METADATA.get(c, {"latlng": [0, 0]})["latlng"]
            for node_id in FULL_ADJ.get(c, set()):
                if node_id in OCEAN_NODE_IDS:
                    o_lat, o_lon = OCEAN_COORDS[node_id]
                    ocean_edge_lat += [c_lat, o_lat, None]
                    ocean_edge_lon += [c_lon, o_lon, None]
        fig.add_trace(go.Scattergeo(
            lat=ocean_edge_lat, lon=ocean_edge_lon, mode="lines",
            line=dict(width=0.4, color="rgba(100,180,200,0.35)", dash="dot"),
            hoverinfo="skip", showlegend=False,
        ))
        # ---- Ocean nodes (grey diamonds, never colored) ----
        o_lats = [OCEAN_COORDS[o][0] for o in OCEAN_NODE_IDS]
        o_lons = [OCEAN_COORDS[o][1] for o in OCEAN_NODE_IDS]
        o_names = [OCEAN_NAMES[o] for o in OCEAN_NODE_IDS]
        fig.add_trace(go.Scattergeo(
            lat=o_lats, lon=o_lons, mode="markers+text",
            marker=dict(size=11, color="#9AA7B4", symbol="diamond", line=dict(color="white", width=1)),
            text=o_names, textposition="top center", textfont=dict(size=9, color="#5B6472"),
            hovertemplate="%{text}<br>(structural node — not colored)<extra></extra>",
            showlegend=False,
        ))

    # ---- Country nodes, colored by the chosen algorithm's result ----
    c_lats, c_lons, c_colors, c_text = [], [], [], []
    for c, color_idx in coloring.items():
        lat, lon = METADATA.get(c, {"latlng": [0, 0]})["latlng"]
        c_lats.append(lat)
        c_lons.append(lon)
        c_colors.append(PALETTE[color_idx % len(PALETTE)])
        name = METADATA.get(c, {}).get("name", c)
        c_text.append(f"{name}<br>Color group: {color_idx}<br>Land borders: {len(COUNTRY_ADJ[c])}")
    fig.add_trace(go.Scattergeo(
        lat=c_lats, lon=c_lons, mode="markers",
        marker=dict(size=6, color=c_colors, line=dict(color="white", width=0.5)),
        text=c_text, hovertemplate="%{text}<extra></extra>",
        showlegend=False,
    ))

    fig.update_layout(
        geo=dict(showframe=False, showcoastlines=True, projection_type="natural earth",
                 landcolor="rgb(245,247,250)", bgcolor="rgba(0,0,0,0)"),
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        height=560,
    )
    return fig


def stat_card(label, value):
    return html.Div([
        html.Div(str(value), className="stat-value"),
        html.Div(label, className="stat-label"),
    ], className="stat-card")


def comparison_table(results):
    rows = []
    for r in results:
        if r["proven_optimal"] is True:
            optimal_text = "YES — proven"
        elif r["proven_optimal"] is False:
            optimal_text = "Not closed"
        else:
            optimal_text = "No guarantee"
        rows.append(html.Tr([
            html.Td(r["label"]),
            html.Td(str(r["colors_used"])),
            html.Td("Yes" if r["valid"] else "NO"),
            html.Td(optimal_text),
            html.Td(f"{r['time_ms']:.2f}"),
        ]))
    header = html.Thead(html.Tr([html.Th(h) for h in ["Algorithm", "Colors", "Valid", "Optimal?", "Time (ms)"]]))
    return html.Table([header, html.Tbody(rows)], className="comparison-table")


# ---------------------------------------------------------------
# Layout
# ---------------------------------------------------------------
app.layout = html.Div([
    html.Div([
        html.H1("World Graph Coloring", className="app-title"),
        html.P(
            "DAA Project — Minimum Colors for 195 Countries "
            "(7 Ocean Nodes Present as Structure Only, Never Colored)",
            className="app-subtitle",
        ),
    ], className="header"),

    html.Div([
        # ---- Left control panel ----
        html.Div([
            html.H3("Controls"),

            html.Label("Algorithm"),
            dcc.Dropdown(
                id="algo-dropdown",
                options=[{"label": spec["label"], "value": key} for key, spec in ALGORITHMS.items()],
                value="branch_and_bound",
                clearable=False,
            ),
            html.Button("Run Algorithm", id="run-btn", n_clicks=0, className="primary-btn"),
            html.Button("Compare All 3", id="compare-btn", n_clicks=0, className="secondary-btn"),

            html.Hr(),
            html.Label("View"),
            dcc.RadioItems(
                id="view-radio",
                options=[
                    {"label": " Colored World Map", "value": "map"},
                    {"label": " Graph View (Countries + Oceans)", "value": "graph"},
                ],
                value="map",
            ),
            dcc.Checklist(
                id="ocean-toggle",
                options=[{"label": " Show ocean nodes & edges", "value": "show"}],
                value=["show"],
            ),

            html.Hr(),
            html.Label("Search a country"),
            dcc.Dropdown(id="country-search", options=COUNTRY_OPTIONS, placeholder="Select a country..."),
            html.Div(id="country-detail", className="country-detail"),
        ], className="left-panel"),

        # ---- Center visualization ----
        html.Div([
            dcc.Loading(dcc.Graph(id="main-map", config={"scrollZoom": True})),
        ], className="center-panel"),

        # ---- Right stats panel ----
        html.Div([
            html.H3("Results"),
            html.Div(id="stats-cards", className="stats-grid"),
            html.H4("Algorithm Comparison"),
            html.Div(id="comparison-area"),
        ], className="right-panel"),
    ], className="main-row"),
], className="app-container")


# ---------------------------------------------------------------
# Callbacks
# ---------------------------------------------------------------
@app.callback(
    Output("main-map", "figure"),
    Output("stats-cards", "children"),
    Output("comparison-area", "children"),
    Input("run-btn", "n_clicks"),
    Input("compare-btn", "n_clicks"),
    Input("view-radio", "value"),
    Input("ocean-toggle", "value"),
    State("algo-dropdown", "value"),
)
def update_dashboard(run_clicks, compare_clicks, view, ocean_toggle, algo_key):
    triggered = ctx.triggered_id

    if triggered == "compare-btn":
        results = run_all_algorithms(COUNTRY_ADJ)
        chosen = next(r for r in results if r["key"] == algo_key)
        comparison = comparison_table(results)
    else:
        chosen = run_algorithm(algo_key, COUNTRY_ADJ)
        comparison = html.P(
            'Click "Compare All 3" to see every algorithm side by side.',
            className="hint-text",
        )

    show_oceans = "show" in (ocean_toggle or [])
    if view == "map":
        fig = build_choropleth(chosen["coloring"])
    else:
        fig = build_graph_view(chosen["coloring"], show_oceans)

    if chosen["proven_optimal"] is True:
        optimal_text = "YES"
    elif chosen["proven_optimal"] is False:
        optimal_text = "Not closed"
    else:
        optimal_text = "No guarantee"

    stats = [
        stat_card("Algorithm", chosen["label"]),
        stat_card("Colored Vertices", len(COUNTRY_ADJ)),
        stat_card("Country Edges", COUNTRY_REPORT["edge_count"]),
        stat_card("Colors Used", chosen["colors_used"]),
        stat_card("Valid", "Yes" if chosen["valid"] else "NO"),
        stat_card("Optimal", optimal_text),
        stat_card("Time (ms)", f"{chosen['time_ms']:.2f}"),
    ]
    return fig, stats, comparison


@app.callback(
    Output("country-detail", "children"),
    Input("country-search", "value"),
    State("algo-dropdown", "value"),
)
def show_country_detail(code, algo_key):
    if not code:
        return None
    result = run_algorithm(algo_key, COUNTRY_ADJ)
    color_idx = result["coloring"].get(code)
    neighbors = sorted(COUNTRY_ADJ.get(code, set()))
    neighbor_names = [METADATA.get(n, {}).get("name", n) for n in neighbors]
    oceans_touched = [OCEAN_NAMES[o] for o in FULL_ADJ.get(code, set()) if o in OCEAN_NODE_IDS]

    return html.Div([
        html.H4(METADATA.get(code, {}).get("name", code)),
        html.P(f"Assigned color group: {color_idx}"),
        html.P(
            f"Land borders ({len(neighbors)}): "
            + (", ".join(neighbor_names) if neighbor_names else "none (island or no land border)")
        ),
        html.P(f"Ocean access: {', '.join(oceans_touched) if oceans_touched else 'landlocked'}"),
    ])


if __name__ == "__main__":
    app.run(debug=True)
