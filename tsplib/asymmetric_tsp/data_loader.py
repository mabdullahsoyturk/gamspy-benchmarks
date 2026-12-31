"""Read TSPLIB asymmetric TSP files into DataFrames.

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
    """Load an instance by name, such as ftv33."""
    if name == "example":
        path = HERE / "data" / "example.atsp"
    else:
        path = instances.locate(HERE, name)
    instance = tsplib.read(path)
    return Data(cities=instance.nodes, distances=instance.distances())


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, len(data.cities), data.distances["distance"].max())
