"""
test_toy_graphs.py
Sanity tests on small graphs with KNOWN chromatic numbers, run before
trusting any algorithm on the real 195-country graph.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from algorithms.greedy import greedy_coloring, num_colors_used, is_valid_coloring
from algorithms.dsatur import dsatur_coloring
from algorithms.branch_and_bound import branch_and_bound_coloring


def make_complete_graph(n):
    nodes = [f"v{i}" for i in range(n)]
    return {v: set(nodes) - {v} for v in nodes}


def make_cycle(n):
    nodes = [f"v{i}" for i in range(n)]
    adj = {v: set() for v in nodes}
    for i in range(n):
        a, b = nodes[i], nodes[(i + 1) % n]
        adj[a].add(b)
        adj[b].add(a)
    return adj


def make_bipartite(n1, n2):
    left = [f"l{i}" for i in range(n1)]
    right = [f"r{i}" for i in range(n2)]
    adj = {v: set() for v in left + right}
    for l in left:
        for r in right:
            adj[l].add(r)
            adj[r].add(l)
    return adj


def make_triangle():
    return make_complete_graph(3)


TEST_CASES = [
    ("Triangle (K3)", make_triangle(), 3),
    ("Cycle C4", make_cycle(4), 2),
    ("Complete graph K4", make_complete_graph(4), 4),
    ("Complete graph K5", make_complete_graph(5), 5),
    ("Bipartite K(3,4)", make_bipartite(3, 4), 2),
]


def run_all():
    print(f"{'Test graph':<20}{'Expected':>10}{'Greedy':>10}{'DSATUR':>10}{'B&B':>10}{'Proven':>10}")
    all_passed = True

    for name, adj, expected in TEST_CASES:
        g_color = greedy_coloring(adj)
        d_color = dsatur_coloring(adj)
        bb_color, proven, bb_colors = branch_and_bound_coloring(adj)

        g_valid, _ = is_valid_coloring(adj, g_color)
        d_valid, _ = is_valid_coloring(adj, d_color)
        bb_valid, _ = is_valid_coloring(adj, bb_color)

        g_n = num_colors_used(g_color)
        d_n = num_colors_used(d_color)

        print(f"{name:<20}{expected:>10}{g_n:>10}{d_n:>10}{bb_colors:>10}{str(proven):>10}")

        # Greedy/DSATUR must be VALID and >= expected (upper bounds only)
        # B&B must be EXACT and match the known chromatic number, and proven=True
        ok = g_valid and d_valid and bb_valid and (bb_colors == expected) and proven
        if not ok:
            all_passed = False
            print(f"  !! FAILED: valid(g={g_valid},d={d_valid},bb={bb_valid}) bb_colors={bb_colors} expected={expected} proven={proven}")

    print("\nALL TESTS PASSED" if all_passed else "\nSOME TESTS FAILED -- fix before running on real data")
    return all_passed


if __name__ == "__main__":
    run_all()
