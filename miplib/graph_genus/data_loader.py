"""Graphs for the genus problem.

`k5` is the complete graph with five vertices, and `k3-3` has two groups of three
vertices and all edges between the groups. The other numbers work in the same way.
`petersen` is the Petersen graph. All other names are files in the GraphML format.
"""

import re
import xml.etree.ElementTree as ElementTree
from itertools import combinations, product
from pathlib import Path

from common.instances import locate

HERE = Path(__file__).parent

Edges = list[tuple[str, str]]


def load(name: str = "k5") -> Edges:
    if name == "petersen":
        numbers = range(5)
        outside = [(f"o{i}", f"o{(i + 1) % 5}") for i in numbers]
        inside = [(f"i{i}", f"i{(i + 2) % 5}") for i in numbers]
        return outside + inside + [(f"o{i}", f"i{i}") for i in numbers]
    if found := re.fullmatch(r"k(\d+)", name):
        vertices = [f"v{i}" for i in range(int(found[1]))]
        return simplify(list(combinations(vertices, 2)))
    if found := re.fullmatch(r"k(\d+)-(\d+)", name):
        one, two = map(int, found.groups())
        first, second = (range(one), range(two))
        edges = product([f"a{i}" for i in first], [f"b{i}" for i in second])
        return simplify(list(edges))
    return simplify(read(locate(HERE, name)))


def read(path: Path) -> Edges:
    edges = {
        frozenset((edge.get("source"), edge.get("target")))
        for edge in ElementTree.parse(path).iterfind(".//{*}edge")
    }
    # An edge from a vertex to itself has only one end.
    return sorted(tuple(sorted(edge)) for edge in edges if len(edge) == 2)


def simplify(edges: Edges) -> Edges:
    """Remove vertices that don't change the genus.

    A vertex with one edge can be drawn anywhere. A vertex with two edges is only a
    point on a line between its neighbors.
    """
    neighbors: dict[str, set[str]] = {}
    for one, two in edges:
        neighbors.setdefault(one, set()).add(two)
        neighbors.setdefault(two, set()).add(one)
    while found := [vertex for vertex, near in neighbors.items() if len(near) <= 2]:
        near = neighbors.pop(found[0])
        for vertex in near:
            neighbors[vertex].remove(found[0])
        if len(near) == 2:
            one, two = near
            # If there is already an edge, the second one can be drawn next to it.
            neighbors[one].add(two)
            neighbors[two].add(one)
    return sorted(
        (one, two) for one, near in neighbors.items() for two in near if one < two
    )
