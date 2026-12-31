"""Read OR-Library Steiner problems and build the grid of lines through the points."""

from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path

import pandas as pd

from common import instances
from or_library.euclidean_steiner.data_loader import parse

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    points: pd.DataFrame  # point, x, y
    corners: pd.DataFrame  # corner, x, y: where two lines of the grid meet
    pieces: pd.DataFrame  # start, end, length: in both directions
    terminals: list[int]  # the corners at which the points are


def load(name: str) -> Data:
    """Load a problem by file and number, such as estein1-9."""
    file, _, number = name.rpartition("-")
    if not file or not number.isdigit():
        raise ValueError(f"{name} isn't a name like estein1-9")
    problems = parse(instances.locate(HERE, file).read_text())
    if not 1 <= int(number) <= len(problems):
        raise ValueError(f"{file} has the problems 1 to {len(problems)}")
    return build_grid(problems[int(number) - 1].points)


def build_grid(points: pd.DataFrame) -> Data:
    """Draw a horizontal and a vertical line through each point."""
    columns, rows = sorted(set(points["x"])), sorted(set(points["y"]))
    number = {
        spot: k
        for k, spot in enumerate(((x, y) for y in rows for x in columns), start=1)
    }
    pieces = [
        (number[x, y], number[right, y], right - x)
        for y in rows
        for x, right in pairwise(columns)
    ]
    pieces += [
        (number[x, y], number[x, above], above - y)
        for x in columns
        for y, above in pairwise(rows)
    ]
    pieces += [(end, start, length) for start, end, length in pieces]
    spots = zip(points["x"], points["y"], strict=True)
    return Data(
        points,
        pd.DataFrame(
            [(k, x, y) for (x, y), k in number.items()], columns=["corner", "x", "y"]
        ),
        pd.DataFrame(pieces, columns=["start", "end", "length"]),
        sorted({number[spot] for spot in spots}),
    )


if __name__ == "__main__":
    # Read every file once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        problems = parse(instances.locate(HERE, name).read_text())
        print(name, len(problems), sorted({len(p.points) for p in problems}))
