"""
branch_and_bound.py
Exact graph coloring via Branch and Bound.

This is the algorithm that actually PROVES the chromatic number, not just
finds *a* valid coloring.

- Branch: at each step, try assigning the current vertex every feasible
  color (a color not used by an already-colored neighbor), recursing into
  each choice. This is exactly backtracking's search tree.
- Bound: the two pruning mechanisms are what turn "backtracking" into
  "branch and bound":
    (a) UPPER BOUND pruning -- we seed the search with the best known
        coloring (from DSATUR). If a partial coloring already uses as many
        colors as the current best full coloring, there is no point
        continuing down that branch, since it cannot possibly beat what
        we already have.
    (b) LOWER BOUND -- the size of the largest clique found in the graph
        is a hard lower bound on chromatic number (a clique of size k
        needs k mutually distinct colors). If upper_bound == lower_bound,
        we can stop immediately and declare optimality proven without
        exhausting the whole search tree.

Finding the TRUE maximum clique is itself NP-hard, so we use a simple greedy
clique heuristic here -- this gives a valid (but not necessarily tight)
lower bound. Say so explicitly in your report; don't claim it's the maximum
clique unless you've verified that some other way.

Vertex order for branching: DSATUR order (most constrained vertex first) --
same principle as the CSP heuristic "most constrained variable first", which
tends to prune the search tree much faster than an arbitrary order.

Worst-case time complexity is exponential (this is expected and correct
to state -- graph coloring is NP-hard). In practice, on a sparse ~195-200
vertex graph with a tight DSATUR seed, the search closes quickly because
most branches get cut off almost immediately by the bound.
"""

from algorithms.dsatur import dsatur_coloring


def _greedy_clique_from_order(adj, nodes):
    clique = []
    for node in nodes:
        if all(node in adj[member] for member in clique):
            clique.append(node)
    return clique


def find_clique_lower_bound(adj):
    """
    Greedy clique heuristic, tried from several different starting orders
    (degree-descending, and starting from each of the top-N highest-degree
    vertices) -- keeps the LARGEST clique found across all attempts.
    Still NOT guaranteed to find the true maximum clique (that's NP-hard in
    general), but multiple attempts give a meaningfully tighter, more honest
    lower bound than a single greedy pass, which matters here: a lower bound
    that's off by even 1 is exactly what forces Branch & Bound into an
    expensive exhaustive search instead of closing quickly.
    """
    by_degree = sorted(adj.keys(), key=lambda n: len(adj[n]), reverse=True)
    best = _greedy_clique_from_order(adj, by_degree)

    # Retry starting the greedy construction from each of the top 15
    # highest-degree vertices, since the fixed order above can miss cliques
    # that a different starting point would have found.
    for start in by_degree[:15]:
        reordered = [start] + [n for n in by_degree if n != start]
        candidate = _greedy_clique_from_order(adj, reordered)
        if len(candidate) > len(best):
            best = candidate

    return len(best)


def _order_by_dsatur(adj, seed_coloring):
    """Order vertices by the color DSATUR assigned them (stable, deterministic)."""
    return sorted(adj.keys(), key=lambda n: (seed_coloring[n], n))


def branch_and_bound_coloring(adj, time_limit_nodes=2_000_000):
    """
    Returns: (color_assignment, proven_optimal: bool, colors_used: int)

    time_limit_nodes caps the number of search-tree nodes explored, as a
    safety valve for a live demo -- if exceeded, returns the best coloring
    found so far and proven_optimal=False (be honest about this in the UI).
    """
    seed = dsatur_coloring(adj)
    upper_bound = len(set(seed.values()))
    lower_bound = find_clique_lower_bound(adj)

    if upper_bound == lower_bound:
        # DSATUR's result already matches the lower bound -- proven optimal
        # without needing to search further.
        return seed, True, upper_bound

    order = _order_by_dsatur(adj, seed)
    best = {"coloring": dict(seed), "num_colors": upper_bound}
    nodes_explored = {"count": 0}

    def backtrack(index, coloring, colors_used_so_far):
        nodes_explored["count"] += 1
        if nodes_explored["count"] > time_limit_nodes:
            return  # bail out; best[] holds best-found-so-far

        if colors_used_so_far >= best["num_colors"]:
            return  # bound: cannot possibly beat the current best

        if index == len(order):
            best["coloring"] = dict(coloring)
            best["num_colors"] = colors_used_so_far
            return

        node = order[index]
        used_by_neighbors = {coloring[n] for n in adj[node] if n in coloring}

        # Try existing colors first (0 .. colors_used_so_far-1), then one new color.
        for c in range(colors_used_so_far):
            if c not in used_by_neighbors:
                coloring[node] = c
                backtrack(index + 1, coloring, colors_used_so_far)
                del coloring[node]

        # Try a brand-new color
        c = colors_used_so_far
        coloring[node] = c
        backtrack(index + 1, coloring, colors_used_so_far + 1)
        del coloring[node]

    backtrack(0, {}, 0)

    proven_optimal = (best["num_colors"] == lower_bound) and (nodes_explored["count"] <= time_limit_nodes)
    return best["coloring"], proven_optimal, best["num_colors"]
