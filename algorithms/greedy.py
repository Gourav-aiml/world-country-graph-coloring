"""
greedy.py
Greedy graph coloring.

Idea: process vertices in some order, assign each vertex the smallest color
not already used by its already-colored neighbors.

Time complexity: O(V + E) with an adjacency-list graph (each vertex is
processed once, each edge checked a constant number of times).
Space complexity: O(V) for the color assignment.

Does NOT guarantee the minimum number of colors -- the result depends
heavily on vertex ordering. We default to descending-degree ordering
(color the most-connected countries first) since that tends to produce
tighter results than an arbitrary order, but it is still just a heuristic.
"""


def greedy_coloring(adj, order=None):
    """
    adj: dict[node] -> set(neighbors)
    order: optional list specifying the vertex processing order.
           Defaults to descending degree order.
    Returns: dict[node] -> color (int, starting at 0)
    """
    if order is None:
        order = sorted(adj.keys(), key=lambda n: len(adj[n]), reverse=True)

    color = {}
    for node in order:
        used_colors = {color[neighbor] for neighbor in adj[node] if neighbor in color}
        c = 0
        while c in used_colors:
            c += 1
        color[node] = c

    return color


def num_colors_used(color_assignment):
    return len(set(color_assignment.values()))


def is_valid_coloring(adj, color_assignment):
    """For every edge (u,v), colors must differ. Never assume validity -- check it."""
    for u, neighbors in adj.items():
        for v in neighbors:
            if color_assignment.get(u) == color_assignment.get(v):
                return False, (u, v)
    return True, None
