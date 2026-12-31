"""Read TSPLIB Hamiltonian cycle files into DataFrames.

The instance example is a small one that we made up.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances, tsplib

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    nodes: list[int]
    edges: pd.DataFrame  # from, to: every edge once, with the smaller node first


def load(name: str) -> Data:
    """Load an instance by name, such as alb1000."""
    if name == "example":
        path = HERE / "data" / "example.hcp"
    else:
        path = instances.locate(HERE, name)
    instance = tsplib.read(path)
    edges = pd.DataFrame(
        {
            "from": instance.edges[["from", "to"]].min(axis=1),
            "to": instance.edges[["from", "to"]].max(axis=1),
        }
    )
    return Data(instance.nodes, edges.drop_duplicates(ignore_index=True))


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, len(data.nodes), len(data.edges))
