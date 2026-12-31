"""Read vehicle routing files from TSPLIB and OR-Library into DataFrames.

The instance example is a small one that we made up, in the format of TSPLIB.
"""

from dataclasses import dataclass
from math import ceil
from pathlib import Path

import numpy as np
import pandas as pd

from common import instances, tsplib

HERE = Path(__file__).parent
# Files without a limit for the time of a route have this number instead.
NO_LIMIT = 999999


@dataclass(frozen=True)
class Data:
    demand: pd.DataFrame  # place, demand: place 0 is the depot
    distance: pd.DataFrame  # from, to, distance: every pair of places, once
    capacity: float
    vehicles: int | None  # None if there can be any number of vehicles
    max_time: float | None = None  # longest time of a route, or None
    drop_time: float = 0  # time at each customer


def load(name: str) -> Data:
    """Load an instance by name, such as eil22 (TSPLIB) or vrpnc6 (OR-Library)."""
    if name == "example":
        path = HERE / "data" / "example.vrp"
    else:
        path = instances.locate(HERE, name)
    return read_tsplib(path) if path.suffix == ".vrp" else read_or_library(path)


def read_tsplib(path: Path) -> Data:
    """Read a TSPLIB file. Its distances are whole numbers."""
    file = tsplib.read(path)
    if file.depots != [1]:
        raise ValueError("The model needs one depot, and it must be the first place.")
    demand = file.demands.sort_values("node")["demand"].to_numpy()
    # The files don't have the number of vehicles. The published values are for the
    # smallest number that can carry all goods.
    vehicles = ceil(demand.sum() / file.capacity)
    return make_data(demand, file.distance_matrix(), file.capacity, vehicles)


def read_or_library(path: Path) -> Data:
    """Read an OR-Library file. Its distances are straight lines and not rounded."""
    numbers = np.array(path.read_text().split(), dtype=float)
    customers, capacity, max_time, drop_time, *depot = numbers[:6]
    table = numbers[6:].reshape(int(customers), 3)  # x, y, demand
    points = np.vstack([depot, table[:, :2]])
    demand = np.array([0, *table[:, 2]])
    distance = np.hypot(*(c[:, None] - c[None, :] for c in points.T))
    limit = None if max_time == NO_LIMIT else max_time
    return make_data(demand, distance, capacity, None, limit, drop_time)


def make_data(demand: np.ndarray, distance: np.ndarray, *others) -> Data:
    """Return the data for a list of demands and a matrix of distances."""
    if demand[0] != 0 or min(demand[1:]) <= 0:
        raise ValueError("The model needs a positive demand for each customer.")
    first, second = np.triu_indices(len(demand), 1)
    return Data(
        pd.DataFrame({"place": range(len(demand)), "demand": demand}),
        pd.DataFrame(
            {"from": first, "to": second, "distance": distance[first, second]}
        ),
        *others,
    )


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, len(data.demand), data.vehicles, data.max_time, data.drop_time)
