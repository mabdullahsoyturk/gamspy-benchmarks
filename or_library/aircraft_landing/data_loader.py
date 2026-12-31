"""Read OR-Library aircraft landing files into DataFrames.

A name such as airland1-2 stands for the planes in the file airland1 and two runways.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent
COLUMNS = [
    "appearance",
    "earliest",
    "target",
    "latest",
    "early_penalty",
    "late_penalty",
]


@dataclass(frozen=True)
class Data:
    runways: int
    # plane, earliest, target and latest landing time, and the penalty for each unit of
    # time before (early_penalty) or after (late_penalty) the target
    planes: pd.DataFrame
    # first, second, separation: time from the landing of the first plane to that of the
    # second one, if they use the same runway
    separations: pd.DataFrame


def load(name: str) -> Data:
    """Load a problem by name, such as airland1-2."""
    file, _, runways = name.partition("-")
    if not runways.isdigit() or int(runways) < 1:
        raise ValueError(f"Add the number of runways to the name, such as {file}-1")
    path = instances.locate(HERE, file)
    # The second number is only needed if the planes appear one after another.
    count, _, *words = path.read_text().split()
    n = int(count)
    size = len(COLUMNS) + n  # numbers for each plane
    if len(words) != n * size:
        raise ValueError(f"{path.name} doesn't match its header")

    planes, separations = [], []
    for plane in range(1, n + 1):
        numbers = [float(word) for word in words[(plane - 1) * size : plane * size]]
        planes.append((plane, *numbers[: len(COLUMNS)]))
        separations += [
            (plane, second, separation)
            for second, separation in enumerate(numbers[len(COLUMNS) :], start=1)
            if second != plane
        ]
    return Data(
        int(runways),
        pd.DataFrame(planes, columns=["plane", *COLUMNS]).drop(columns="appearance"),
        pd.DataFrame(separations, columns=["first", "second", "separation"]),
    )


if __name__ == "__main__":
    # Read every file once, to check that the parser handles all of them.
    for file in instances.names(HERE):
        data = load(f"{file}-1")
        print(file, len(data.planes))
