"""Read OR-Library files for vehicle routing on a sparse feasibility graph."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    longest: float  # largest length of a route, including the allowances for its stops
    places: pd.DataFrame  # place, x, y, allowance: place 0 is the depot
    roads: pd.DataFrame  # start, end: pairs of places that can follow each other, once


def load(name: str) -> Data:
    """Load a problem by name, such as vrpfeas1."""
    lines = instances.locate(HERE, name).read_text().splitlines()
    return parse([line.split() for line in lines if line.strip()])


def parse(rows: list[list[str]]) -> Data:
    customers = int(rows[0][0])
    capacity, longest = map(float, rows[0][1:])
    places = [(0, *map(float, rows[1]), 0.0)]
    total_load = 0.0
    for number, row in enumerate(rows[2 : customers + 2], start=1):
        x, y, demand, allowance = map(float, row)
        places.append((number, x, y, allowance))
        total_load += demand
    if total_load > capacity:
        raise ValueError("The model needs vehicles that can carry all goods at once")
    if any(allowance <= 0 for _, _, _, allowance in places[1:]):
        raise ValueError("The model needs a positive allowance for each customer")

    # The file lists each road twice, once for each direction.
    pairs = {tuple(map(int, row)) for row in rows[customers + 2 :]}
    if any((end, start) not in pairs for start, end in pairs):
        raise ValueError("Each road has to be in the file twice, as i, j and as j, i")
    return Data(
        longest,
        pd.DataFrame(places, columns=["place", "x", "y", "allowance"]),
        pd.DataFrame(
            sorted((start, end) for start, end in pairs if start < end),
            columns=["start", "end"],
        ),
    )


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, len(data.places) - 1, data.longest, len(data.roads))
