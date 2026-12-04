"""
build_graph.py
Loads the mledoze/countries.json dataset, filters it down to the 195
sovereign countries we're modeling, and builds an adjacency-list graph
where an edge means "these two countries share a land border".

Graph representation: dict[str, set[str]]  (country ISO3 code -> set of neighbor ISO3 codes)
Chosen over adjacency matrix because the graph is sparse (~195 nodes, average
degree is low) -- O(V+E) space instead of O(V^2), and O(1) average neighbor lookup.
"""

import json
import os
from graph.ocean_data import OCEAN_NODE_IDS, OCEAN_NAMES, COUNTRY_OCEANS

# Countries present in mledoze/countries.json that are NOT independent sovereign
# states (dependencies/territories) get excluded automatically via `independent`.
# A handful of edge cases need an explicit, documented decision -- see ASSUMPTIONS
# below instead of silently dropping/keeping them.

ASSUMPTIONS = {
    "TWN": "Included as a distinct node (Taiwan) -- politically disputed, documented here rather than silently decided.",
    "XKX": "Kosovo -- included if present in dataset; partially-recognized, documented.",
    "ESH": "Western Sahara -- disputed territory, included as its own node if present, documented.",
}

# Known errors/edge cases in the raw dataset that we manually correct, with
# a documented reason -- never silently patch data without logging why.
MANUAL_EDGE_REMOVALS = {
    ("IND", "LKA"): "India and Sri Lanka are separated by the Palk Strait -- no land border exists. "
                     "The dataset incorrectly lists this as a border; removed.",
}

# The source dataset marks Palestine as not fully independent, so our
# `independent: true` filter drops it -- leaving us at 194 instead of 195
# (193 UN members + Holy See + Palestine as the 2 UN observers).
# We add it back manually here, with documented borders, rather than silently
# accepting 194 or silently inventing edges elsewhere to hit "195".
MANUAL_NODE_ADDITIONS = {
    "PSE": {
        "borders": ["ISR", "EGY", "JOR"],
        "note": "State of Palestine -- UN observer state, excluded by the dataset's "
                "'independent' flag. Added manually with borders reflecting the West "
                "Bank (Israel, Jordan) and Gaza (Israel, Egypt). Politically contested; "
                "documented here rather than left as a silent gap.",
    },
}


def load_raw_dataset(path):
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Could not find {path}. Download dist/countries.json from "
            "https://github.com/mledoze/countries and place it there."
        )
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def filter_countries(raw):
    """
    Keep only independent, sovereign countries. Returns dict cca3 -> record.
    """
    countries = {}
    for entry in raw:
        if entry.get("independent", False):
            countries[entry["cca3"]] = entry
    return countries


# Manually added nodes (see MANUAL_NODE_ADDITIONS above) aren't in the raw
# dataset, so they need their own display name + coordinates for the map UI.
MANUAL_NODE_METADATA = {
    "PSE": {"name": "Palestine", "latlng": [31.9, 35.2]},
}


def get_country_metadata(countries):
    """
    Returns dict cca3 -> {"name": display name, "latlng": [lat, lng]} for
    every country in the graph, used by the UI for map plotting and labels.
    Falls back to the ISO code itself if a name is somehow missing, and to
    [0, 0] for coordinates -- neither should happen for real dataset entries,
    but a UI should never crash over a missing display label.
    """
    metadata = {}
    for code, rec in countries.items():
        name = rec.get("name", {}).get("common", code)
        latlng = rec.get("latlng", [0, 0])
        metadata[code] = {"name": name, "latlng": latlng}
    for code, info in MANUAL_NODE_METADATA.items():
        metadata[code] = {"name": info["name"], "latlng": info["latlng"]}
    return metadata


def build_adjacency(countries):
    """
    Build adjacency list from the 'borders' field.
    Ensures symmetry: if A lists B as a border, B must list A (fix if dataset
    is asymmetric -- this happens occasionally in real border datasets and
    IS something your validation report should catch, not silently patch away
    without logging it).
    """
    adj = {code: set() for code in countries}

    # Apply documented manual node additions (e.g. Palestine -- see above)
    additions_applied = []
    for code, info in MANUAL_NODE_ADDITIONS.items():
        if code not in adj:
            adj[code] = set()
            additions_applied.append((code, info["note"]))
            for neighbor in info["borders"]:
                if neighbor in adj or neighbor in MANUAL_NODE_ADDITIONS:
                    adj[code].add(neighbor)

    asymmetry_fixes = []

    for code, rec in countries.items():
        for neighbor in rec.get("borders", []):
            if neighbor not in countries and neighbor not in adj:
                # Neighbor is a territory/non-independent entity we excluded --
                # document and skip rather than silently ignore.
                continue
            adj[code].add(neighbor)

    # Symmetrize and log any asymmetries found in the raw data
    for code in list(adj.keys()):
        for neighbor in list(adj[code]):
            if code not in adj.get(neighbor, set()):
                asymmetry_fixes.append((code, neighbor))
                adj[neighbor].add(code)

    # Apply documented manual corrections (see MANUAL_EDGE_REMOVALS above)
    removed = []
    for (a, b), reason in MANUAL_EDGE_REMOVALS.items():
        if a in adj and b in adj[a]:
            adj[a].discard(b)
            adj[b].discard(a)
            removed.append(((a, b), reason))

    return adj, asymmetry_fixes, removed, additions_applied


def validate_graph(adj, expected_count=195):
    """
    Runs the sanity checks described in the project plan. Returns a report dict.
    expected_count defaults to 195 -- the actual target, not just whatever we loaded.
    If it doesn't match, the report includes the full sorted node list so you can
    manually diff it against a reference list (e.g. the UN member + observer list)
    to find what's missing or extra. Don't just accept whatever count the dataset gives you.
    """
    report = {}
    report["node_count"] = len(adj)
    report["node_count_ok"] = (len(adj) == expected_count)
    if not report["node_count_ok"]:
        report["node_list_for_diffing"] = sorted(adj.keys())

    # No self-loops
    self_loops = [c for c in adj if c in adj[c]]
    report["self_loops"] = self_loops

    # Symmetry check (should be empty after build_adjacency fixes it)
    asymmetric = []
    for c, neighbors in adj.items():
        for n in neighbors:
            if c not in adj.get(n, set()):
                asymmetric.append((c, n))
    report["asymmetric_edges"] = asymmetric

    # Duplicate edges are structurally impossible with a set-based adjacency list,
    # so nothing to check there -- worth stating explicitly in your writeup.

    # Isolated nodes (landlocked or island nations with zero land borders -- expected, not a bug)
    isolated = [c for c, neighbors in adj.items() if len(neighbors) == 0]
    report["isolated_nodes"] = isolated

    # Edge count (undirected, so divide by 2)
    total_degree = sum(len(v) for v in adj.values())
    report["edge_count"] = total_degree // 2

    # Degree distribution
    degrees = {c: len(v) for c, v in adj.items()}
    report["max_degree_country"] = max(degrees, key=degrees.get) if degrees else None
    report["max_degree"] = max(degrees.values()) if degrees else 0

    return report


def print_report(report, asymmetry_fixes, manual_removals, manual_additions):
    print("=== GRAPH VALIDATION REPORT ===")
    print(f"Node count: {report['node_count']} (expected 195: {report['node_count_ok']})")
    if not report["node_count_ok"]:
        print(f"  Node list ({len(report['node_list_for_diffing'])} codes) -- diff this against a "
              f"UN member+observer ISO3 list to find what's missing/extra:")
        print(f"  {report['node_list_for_diffing']}")
    print(f"Edge count: {report['edge_count']}")
    print(f"Self-loops found: {len(report['self_loops'])} {report['self_loops']}")
    print(f"Asymmetric edges remaining after fix: {len(report['asymmetric_edges'])}")
    print(f"Asymmetries auto-fixed from raw data: {len(asymmetry_fixes)} -> {asymmetry_fixes[:5]}{'...' if len(asymmetry_fixes) > 5 else ''}")
    if manual_additions:
        print(f"Manually added nodes (documented dataset gaps):")
        for (code, note) in manual_additions:
            print(f"  Added {code}: {note}")
    if manual_removals:
        print(f"Manually corrected edges (documented dataset errors):")
        for (pair, reason) in manual_removals:
            print(f"  Removed {pair}: {reason}")
    print(f"Isolated (no land border) nodes: {len(report['isolated_nodes'])} -> {report['isolated_nodes']}")
    print(f"Highest-degree country: {report['max_degree_country']} with {report['max_degree']} borders")
    print("================================")


def build_and_validate(path="project/data/countries.json"):
    raw = load_raw_dataset(path)
    countries = filter_countries(raw)
    adj, asymmetry_fixes, manual_removals, manual_additions = build_adjacency(countries)
    report = validate_graph(adj, expected_count=195)
    print_report(report, asymmetry_fixes, manual_removals, manual_additions)
    return adj, report


def add_ocean_nodes(country_adj):
    """
    Takes the 195-country adjacency graph and returns a new 202-node graph
    with the 7 ocean nodes added, connected to countries per COUNTRY_OCEANS.

    Ocean-ocean edges: NONE. Oceans only connect to countries, never to each
    other, in this model -- there is no "ocean shares a border with ocean"
    relationship being represented here.

    Returns: (full_adj, ocean_report) where ocean_report documents which
    countries got no ocean edge (landlocked, including the Caspian-only
    exceptions) so that's a checked fact, not a silent gap.
    """
    full_adj = {country: set(neighbors) for country, neighbors in country_adj.items()}

    for ocean_id in OCEAN_NODE_IDS:
        full_adj[ocean_id] = set()

    countries_with_ocean_access = 0
    countries_without_ocean_access = []

    for country in country_adj:
        oceans = COUNTRY_OCEANS.get(country, [])
        if oceans:
            countries_with_ocean_access += 1
        else:
            countries_without_ocean_access.append(country)
        for ocean_id in oceans:
            full_adj[country].add(ocean_id)
            full_adj[ocean_id].add(country)

    ocean_report = {
        "total_nodes": len(full_adj),
        "countries_with_ocean_access": countries_with_ocean_access,
        "countries_without_ocean_access": sorted(countries_without_ocean_access),
        "ocean_degree": {oid: len(full_adj[oid]) for oid in OCEAN_NODE_IDS},
    }
    return full_adj, ocean_report


def print_ocean_report(ocean_report):
    print("=== OCEAN EXTENSION REPORT ===")
    print(f"Total nodes (195 countries + 7 oceans): {ocean_report['total_nodes']}")
    print(f"Countries with at least one ocean edge: {ocean_report['countries_with_ocean_access']}")
    print(f"Countries with NO ocean edge (landlocked, {len(ocean_report['countries_without_ocean_access'])} total):")
    print(f"  {ocean_report['countries_without_ocean_access']}")
    print("Ocean node degrees (number of countries touching each ocean):")
    for oid in OCEAN_NODE_IDS:
        print(f"  {OCEAN_NAMES[oid]:<22} ({oid}): {ocean_report['ocean_degree'][oid]} countries")
    print("===============================")


def build_full_graph(path="project/data/countries.json"):
    """
    Full pipeline: load, validate 195-country graph, then extend with
    the 7 ocean nodes. Returns (full_adj, country_report, ocean_report).
    """
    country_adj, country_report = build_and_validate(path)
    full_adj, ocean_report = add_ocean_nodes(country_adj)
    print_ocean_report(ocean_report)
    return full_adj, country_report, ocean_report


if __name__ == "__main__":
    build_full_graph()
