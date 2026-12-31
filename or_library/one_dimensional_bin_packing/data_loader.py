"""Read OR-Library bin packing files and find the possible places for each item size.

Each file contains several problems with names. For example, binpack1-u120_00 stands for
the problem u120_00 in the file binpack1.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    capacity: int
    items: pd.DataFrame  # size, count: number of items of each size, largest first
    places: pd.DataFrame  # start, size, end: positions in a bin that an item can take


def load(name: str) -> Data:
    """Load a problem by name, such as binpack1-u120_00."""
    file, _, problem = name.partition("-")
    problems = load_file(file)
    if problem not in problems:
        raise ValueError(f"Use {file}- and one of these: {', '.join(problems)}")
    return problems[problem]


def load_file(file: str) -> dict[str, Data]:
    """Load all problems in a file, such as binpack1."""
    words = instances.locate(HERE, file).read_text().split()
    problems = {}
    position = 1
    for _ in range(int(words[0])):
        # The fourth value is the number of bins in the best known solution.
        name, capacity, count, _ = words[position : position + 4]
        start, position = position + 4, position + 4 + int(count)
        problems[name] = make_data(
            _scale(capacity), [_scale(size) for size in words[start:position]]
        )
    if position != len(words):
        raise ValueError(f"{file} has more values than expected")
    return problems


def _scale(size: str) -> int:
    """Turn a size into an integer. Some files have sizes such as 49.5."""
    scaled = round(float(size) * 10)
    if abs(scaled - float(size) * 10) > 1e-6:
        raise ValueError(f"{size} has more than one decimal")
    return scaled


def make_data(capacity: int, sizes: list[int]) -> Data:
    items = pd.Series(sizes).value_counts().sort_index(ascending=False)
    return Data(
        capacity=capacity,
        items=pd.DataFrame({"size": items.index, "count": items.to_numpy()}),
        places=pd.DataFrame(
            find_places(capacity, items.to_dict()), columns=["start", "size", "end"]
        ),
    )


def find_places(capacity: int, items: dict[int, int]) -> list[tuple[int, int, int]]:
    """Find all places for items if each bin is filled from the largest to the smallest.

    The order of the items in a bin doesn't matter, so one order is enough.
    """
    places = set()
    reached = {0}
    for size, count in items.items():
        starts = reached
        for _ in range(count):
            starts = {start for start in starts if start + size <= capacity}
            places |= {(start, size, start + size) for start in starts}
            starts = {start + size for start in starts}
            reached = reached | starts
    return sorted(places)


if __name__ == "__main__":
    # Read every file once, to check that the parser handles all of them.
    for file in instances.names(HERE):
        for problem, data in load_file(file).items():
            count = data.items["count"].sum()
            print(f"{file}-{problem}", count, len(data.items), len(data.places))
