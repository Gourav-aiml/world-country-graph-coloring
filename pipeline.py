"""
pipeline.py
Shared data-loading and algorithm-running logic used by BOTH the CLI
(main.py) and the UI (app.py), so the two never duplicate or drift from
each other. All it does is call the existing functions in graph/ and
algorithms/ in the right order and package the results.
"""

import time
import os

from graph.build_graph import (
    load_raw_dataset, filter_countries, build_adjacency, validate_graph,
    add_ocean_nodes, get_country_metadata,
)
from graph.ocean_data import OCEAN_NODE_IDS, OCEAN_NAMES, OCEAN_COORDS
from algorithms.greedy import greedy_coloring, num_colors_used, is_valid_coloring
from algorithms.dsatur import dsatur_coloring
from algorithms.branch_and_bound import branch_and_bound_coloring

DEFAULT_DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "countries.json")

ALGORITHMS = {
    "greedy": {"label": "Greedy", "fn": greedy_coloring, "exact": False},
    "dsatur": {"label": "DSATUR", "fn": dsatur_coloring, "exact": False},
    "branch_and_bound": {"label": "Branch & Bound", "fn": branch_and_bound_coloring, "exact": True},
}


def load_everything(path=DEFAULT_DATA_PATH):
    """
    One-time load: dataset -> filtered countries -> validated country graph
    -> full 202-node structural graph with oceans -> display metadata.

    Returns a dict with everything the UI or CLI needs:
      country_adj, country_report, full_adj, ocean_report, metadata
    """
    raw = load_raw_dataset(path)
    countries = filter_countries(raw)
    metadata = get_country_metadata(countries)

    country_adj, asymmetry_fixes, manual_removals, manual_additions = build_adjacency(countries)
    country_report = validate_graph(country_adj, expected_count=195)
    full_adj, ocean_report = add_ocean_nodes(country_adj)

    return {
        "country_adj": country_adj,
        "country_report": country_report,
        "full_adj": full_adj,
        "ocean_report": ocean_report,
        "metadata": metadata,
        "asymmetry_fixes": asymmetry_fixes,
        "manual_removals": manual_removals,
        "manual_additions": manual_additions,
    }


def run_algorithm(key, country_adj):
    """
    Runs ONE named algorithm on the country-only subgraph (oceans are never
    colored -- see graph/ocean_data.py for why) and returns a result dict
    with real, freshly-measured values. Never caches a stale timing number.
    """
    if key not in ALGORITHMS:
        raise ValueError(f"Unknown algorithm '{key}'. Choose from {list(ALGORITHMS)}.")

    spec = ALGORITHMS[key]
    start = time.perf_counter()
    raw_result = spec["fn"](country_adj)
    elapsed_ms = (time.perf_counter() - start) * 1000

    if key == "branch_and_bound":
        coloring, proven_optimal, colors_used = raw_result
    else:
        coloring = raw_result
        colors_used = num_colors_used(coloring)
        proven_optimal = None  # heuristics never claim optimality either way

    valid, bad_edge = is_valid_coloring(country_adj, coloring)

    return {
        "key": key,
        "label": spec["label"],
        "is_exact": spec["exact"],
        "coloring": coloring,
        "colors_used": colors_used,
        "valid": valid,
        "bad_edge": bad_edge,
        "proven_optimal": proven_optimal,
        "time_ms": elapsed_ms,
    }


def run_all_algorithms(country_adj):
    """Runs all three algorithms and returns a list of result dicts, in a
    fixed display order (Greedy, DSATUR, Branch & Bound)."""
    return [run_algorithm(key, country_adj) for key in ("greedy", "dsatur", "branch_and_bound")]
