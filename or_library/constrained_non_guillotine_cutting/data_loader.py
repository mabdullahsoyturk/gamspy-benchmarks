"""Read OR-Library non-guillotine cutting files and find the possible positions.

Each file contains several problems. A name such as ngcutap-2 stands for the second
problem in the file ngcutap.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    length: int  # of the plate
    width: int
    pieces: pd.DataFrame  # piece, length, width, min, max, value
    x_positions: list[int]  # where the left side of a piece can be
    y_positions: list[int]  # where the lower side of a piece can be


def load(name: str) -> Data:
    """Load a problem by name, such as ngcutap-1."""
    file, _, number = name.partition("-")
    problems = load_file(file)
    if not number.isdigit() or not 1 <= int(number) <= len(problems):
        raise ValueError(f"Use a name from {file}-1 to {file}-{len(problems)}")
    return problems[int(number) - 1]


def load_file(file: str) -> list[Data]:
    """Load all problems in a file, such as ngcutap."""
    numbers = [int(word) for word in instances.locate(HERE, file).read_text().split()]
    problems = []
    position = 1
    for _ in range(numbers[0]):
        count, length, width = numbers[position : position + 3]
        start, position = position + 3, position + 3 + 5 * count
        pieces = pd.DataFrame(
            [numbers[row : row + 5] for row in range(start, position, 5)],
            columns=["length", "width", "min", "max", "value"],
        )
        pieces.insert(0, "piece", range(1, count + 1))
        problems.append(
            Data(
                length=length,
                width=width,
                pieces=pieces,
                x_positions=find_positions(pieces["length"], pieces["max"], length),
                y_positions=find_positions(pieces["width"], pieces["max"], width),
            )
        )
    if position != len(numbers):
        raise ValueError(f"{file} has more numbers than expected")
    return problems


def find_positions(sizes: pd.Series, counts: pd.Series, limit: int) -> list[int]:
    """Find the positions where a piece can start.

    All pieces can be pushed to the left and down until they touch another piece or the
    side of the plate. So a piece starts at 0 or at a sum of sizes of other pieces.
    """
    positions = {0}
    for size, count in zip(sizes, counts, strict=True):
        starts = positions
        for _ in range(min(count, limit // size)):
            starts = {start + size for start in starts if start + size < limit}
            positions = positions | starts
    return sorted(positions)


if __name__ == "__main__":
    # Read every file once, to check that the parser handles all of them.
    for file in instances.names(HERE):
        for number, data in enumerate(load_file(file), start=1):
            print(f"{file}-{number}", data.length, data.width, len(data.pieces))
