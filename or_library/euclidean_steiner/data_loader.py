"""Read OR-Library Euclidean Steiner problems into DataFrames."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    points: pd.DataFrame  # point, x, y


def load(name: str) -> Data:
    """Load a problem by file and number, such as estein1-9."""
    file, _, number = name.rpartition("-")
    if not file or not number.isdigit():
        raise ValueError(f"{name} isn't a name like estein1-9")
    problems = parse(instances.locate(HERE, file).read_text())
    if not 1 <= int(number) <= len(problems):
        raise ValueError(f"{file} has the problems 1 to {len(problems)}")
    return problems[int(number) - 1]


def parse(text: str) -> list[Data]:
    """Return all problems of a file."""
    # estein1 starts with a note, which ends with a line of dashes.
    *_, text = text.split("-----")
    count, *numbers = text.strip("-").split()
    problems = []
    for _ in range(int(count)):
        size, numbers = int(numbers[0]), numbers[1:]
        coordinates, numbers = numbers[: 2 * size], numbers[2 * size :]
        if len(coordinates) != 2 * size:
            raise ValueError("The file has fewer points than its header says")
        points = pd.DataFrame(
            {
                "point": range(1, size + 1),
                "x": [float(value) for value in coordinates[::2]],
                "y": [float(value) for value in coordinates[1::2]],
            }
        )
        problems.append(Data(points))
    if numbers:
        raise ValueError("The file has more numbers than its header says")
    return problems


if __name__ == "__main__":
    # Read every file once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        problems = parse(instances.locate(HERE, name).read_text())
        print(name, len(problems), sorted({len(p.points) for p in problems}))
