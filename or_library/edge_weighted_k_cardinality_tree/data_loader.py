"""Read KCTLIB edge-weighted k-cardinality tree problems into DataFrames.

A name such as g25-4-01-20 stands for the graph g25-4-01 and trees with 20 edges.
The graph example is a small one that we made up, so example-6 is a problem, too.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    size: int  # number of edges in the tree
    nodes: list[int]
    edges: pd.DataFrame  # start, end, weight: each edge once


def load(name: str) -> Data:
    """Load a problem by name, such as g25-4-01-20."""
    graph, _, size = name.rpartition("-")
    if graph not in ["example", *instances.names(HERE)] or not size.isdigit():
        raise ValueError("Use a name such as g25-4-01-20, for g25-4-01 with 20 edges")
    if graph == "example":
        path = HERE / "data" / "example.dat"
    else:
        path = instances.locate(HERE, graph)
    return parse(path.read_text(), int(size))


def parse(text: str, size: int) -> Data:
    nodes, edges, *numbers = text.split()
    if len(numbers) != 3 * int(edges):
        raise ValueError("The number of edges doesn't match the header")
    if not 1 <= size < int(nodes):
        raise ValueError(f"A tree in this graph has 1 to {int(nodes) - 1} edges")
    rows = [
        # Some files have weights such as 11.000.
        (int(start), int(end), float(weight))
        for start, end, weight in zip(*[iter(numbers)] * 3, strict=True)
    ]
    return Data(
        size,
        list(range(1, int(nodes) + 1)),
        pd.DataFrame(rows, columns=["start", "end", "weight"]),
    )


if __name__ == "__main__":
    # Read every graph once, to check that the parser handles all of them.
    for graph in instances.names(HERE):
        data = load(f"{graph}-20")
        print(graph, len(data.nodes), len(data.edges))
