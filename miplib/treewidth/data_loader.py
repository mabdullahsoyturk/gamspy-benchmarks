"""Mycielski graphs.

`myciel1` is two vertices with an edge. The next graph has a copy of each vertex and one
more vertex. The copy of a vertex has edges to the neighbors of this vertex, and the new
vertex has edges to all copies. `myciel3` and the larger graphs are in the DIMACS
collection of graphs for coloring problems.
"""

Edges = list[tuple[int, int]]


def load(name: str = "myciel3") -> Edges:
    level = int(name.removeprefix("myciel"))
    size, edges = 2, [(1, 2)]
    for _ in range(level - 1):
        copies = [(one, two + size) for one, two in edges]
        copies += [(two, one + size) for one, two in edges]
        last = 2 * size + 1
        edges += copies + [(vertex + size, last) for vertex in range(1, size + 1)]
        size = last
    return sorted((min(edge), max(edge)) for edge in edges)
