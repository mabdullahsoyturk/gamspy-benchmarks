"""Read problem files for two-echelon vehicle routing."""

import math
from dataclasses import dataclass
from itertools import product
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    trucks: int  # they bring goods from the depot to the satellites
    truck_capacity: int
    vans: int  # they bring goods from the satellites to the customers
    van_capacity: int
    satellites: (
        int  # place 0 is the depot, then come the satellites, then the customers
    )
    demand: pd.DataFrame  # place, demand: only for customers
    distance: pd.DataFrame  # start, end, distance


def load(name: str) -> Data:
    """Load a problem by name, such as E-n13-k4-4."""
    return parse(instances.locate(HERE, name).read_text())


def parse(text: str) -> Data:
    fields = {}
    sections = {}
    rows = []
    for line in text.splitlines():
        words = line.replace(":", " : ").split()
        if not words:
            continue
        if words[0].endswith("SECTION"):
            # Many files have MAND_SECTION instead of DEMAND_SECTION.
            title = words[0].replace("DEMAND", "MAND")
            rows = sections[title] = []
        elif words[1:2] == [":"]:
            fields[words[0]] = " ".join(words[2:])
        else:
            rows.append(words)
    satellites = int(fields["SATELLITES"])
    customers = int(fields["CUSTOMERS"])
    first = satellites + 1
    places = range(first + customers)

    if "EDGE_WEIGHT_SECTION" in sections:
        # These files give all distances, and number the places as we do.
        matrix = [
            [int(word) for word in row] for row in sections["EDGE_WEIGHT_SECTION"]
        ]
        demands = [int(demand) for _, demand in sections["MAND_SECTION"]][first:]
    else:
        # These files give coordinates, and number the satellites separately.
        depot, *others = sections["NODE_COORD_SECTION"]
        points = [
            (float(x), float(y))
            for _, x, y in [depot, *sections["SATELLITE_SECTION"], *others]
        ]
        matrix = [[math.dist(a, b) for b in points] for a in points]
        demands = [int(demand) for _, demand in sections["MAND_SECTION"]][-customers:]
    if len(demands) != customers or {len(matrix), *map(len, matrix)} != {len(places)}:
        raise ValueError("The file doesn't have the number of places that it states")
    if any(matrix[i][j] != matrix[j][i] for i, j in product(places, places)):
        raise ValueError("The model needs the same distance in both directions")
    if min(demands) <= 0:
        raise ValueError("The model needs a positive demand for each customer")

    return Data(
        trucks=int(fields["L1FLEET"]),
        truck_capacity=int(fields["L1CAPACITY"]),
        vans=int(fields["L2FLEET"]),
        van_capacity=int(fields["L2CAPACITY"]),
        satellites=satellites,
        demand=pd.DataFrame(
            enumerate(demands, start=first), columns=["place", "demand"]
        ),
        distance=pd.DataFrame(
            [(i, j, matrix[i][j]) for i, j in product(places, places) if i != j],
            columns=["start", "end", "distance"],
        ),
    )


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(
            name,
            data.satellites,
            len(data.demand),
            (data.trucks, data.truck_capacity),
            (data.vans, data.van_capacity),
            data.demand["demand"].sum(),
            data.demand["demand"].max(),
        )
