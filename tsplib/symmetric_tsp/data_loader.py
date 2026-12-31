"""Read TSPLIB symmetric TSP files into DataFrames.

The instance example is a small one that we made up.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances, tsplib

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    cities: list[int]
    distances: pd.DataFrame  # from, to, distance: every ordered pair of cities


def load(name: str) -> Data:
    """Load an instance by name, such as dantzig42."""
    if name == "example":
        path = HERE / "data" / "example.tsp"
    else:
        path = instances.locate(HERE, name)
    instance = tsplib.read(path)
    return Data(cities=instance.nodes, distances=instance.distances())


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them. The
    # distances are left out, because the largest instances have billions.
    for name in instances.names(HERE):
        instance = tsplib.read(instances.locate(HERE, name))
        print(name, instance.dimension, instance.weight_type)
