"""Read OR-Library graph coloring files and find the possible color groups."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Graph:
    nodes: list[int]
    edges: list[tuple[int, int]]


@dataclass(frozen=True)
class Data:
    nodes: list[int]
    groups: list[int]
    members: pd.DataFrame  # node, group: which nodes are in which group


def load(name: str) -> Data:
    """Load an instance by name, such as gcol3."""
    return find_groups(read_graph(name))


def read_graph(name: str) -> Graph:
    lines = [line.split() for line in instances.locate(HERE, name).open()]
    # The line "p edge 100 2482" has the number of nodes and edges, and a line such as
    # "e 1 4" is an edge.
    count = next(int(line[2]) for line in lines if line and line[0] == "p")
    return Graph(
        nodes=list(range(1, count + 1)),
        edges=[(int(line[1]), int(line[2])) for line in lines if line[:1] == ["e"]],
    )


def find_groups(graph: Graph) -> Data:
    """Find all groups of nodes that can share a color and can't be extended."""
    neighbors: dict[int, set[int]] = {node: set() for node in graph.nodes}
    for a, b in graph.edges:
        neighbors[a].add(b)
        neighbors[b].add(a)
    everyone = set(graph.nodes)
    compatible = {node: everyone - neighbors[node] - {node} for node in graph.nodes}

    groups = list(_extend(set(), everyone, set(), compatible))
    return Data(
        nodes=graph.nodes,
        groups=list(range(1, len(groups) + 1)),
        members=pd.DataFrame(
            [
                (node, number)
                for number, group in enumerate(groups, start=1)
                for node in sorted(group)
            ],
            columns=["node", "group"],
        ),
    )


def _extend(
    group: set[int], candidates: set[int], done: set[int], compatible: dict
) -> Iterator[set[int]]:
    """Yield all groups that contain the given one (the Bron-Kerbosch algorithm).

    The candidates can still join the group. The nodes in done could join too, but all
    groups that contain them were already found.
    """
    if not candidates and not done:
        yield group
        return
    # A group that can't be extended contains the pivot or one of its neighbors, so the
    # other candidates can wait.
    pivot = max(candidates | done, key=lambda node: len(candidates & compatible[node]))
    for node in candidates - compatible[pivot]:
        yield from _extend(
            group | {node},
            candidates & compatible[node],
            done & compatible[node],
            compatible,
        )
        candidates = candidates - {node}
        done = done | {node}


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        graph = read_graph(name)
        print(name, len(graph.nodes), len(graph.edges))
