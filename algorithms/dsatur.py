"""
dsatur.py
DSATUR (Degree of Saturation) graph coloring.

Saturation degree of a vertex = number of DISTINCT colors already used among
its colored neighbors (not the count of colored neighbors -- two neighbors
with the same color only count once).

Algorithm:
    1. Start with all vertices uncolored.
    2. Repeatedly pick the uncolored vertex with the HIGHEST saturation degree.
       Tie-break by highest plain degree (most neighbors) in the ORIGINAL graph.
       Further ties broken arbitrarily (we use insertion order, which is
       deterministic given a fixed input order -- worth mentioning in viva
       since "arbitrary" tie-breaks should still be reproducible).
    3. Assign it the smallest color not used by its colored neighbors.
    4. Update saturation degrees of its uncolored neighbors.
    5. Repeat until all vertices are colored.

Why DSATUR usually beats plain greedy: it colors the most "constrained"
vertices first (the ones already boxed in by many different neighbor colors),
which tends to avoid the late-stage situation where a vertex has no good
option left and needs a brand new color.

Complexity: with the straightforward array/dict scan for "highest saturation
degree" at each of V steps, this is O(V^2) overall for a graph of this size
(fine for ~195-202 vertices). A priority-queue-based implementation can bring
this down to roughly O((V+E) log V), but that is NOT what is implemented here
-- don't overclaim it in your report.

Does NOT guarantee the minimum number of colors. It is a heuristic, same
category as Greedy, just a better-informed one.
"""


def dsatur_coloring(adj):
    nodes = list(adj.keys())
    degree = {n: len(adj[n]) for n in nodes}

    color = {}
    saturation = {n: set() for n in nodes}  # set of distinct neighbor colors used so far
    uncolored = set(nodes)

    while uncolored:
        # Pick vertex with highest saturation degree, tie-break by degree,
        # then by a stable order (sorted node id) for reproducibility.
        next_node = max(
            uncolored,
            key=lambda n: (len(saturation[n]), degree[n], n)
        )

        used_colors = saturation[next_node]
        c = 0
        while c in used_colors:
            c += 1
        color[next_node] = c
        uncolored.remove(next_node)

        # Update saturation degree of uncolored neighbors
        for neighbor in adj[next_node]:
            if neighbor in uncolored:
                saturation[neighbor].add(c)

    return color
