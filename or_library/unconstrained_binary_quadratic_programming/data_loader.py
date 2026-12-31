"""Read OR-Library binary quadratic programming files into DataFrames.

Each file contains several problems. A name such as bqp50-2 stands for the second
problem in the file bqp50.
"""

import gzip
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    items: list[int]
    values: pd.DataFrame  # item, other, value: both (1, 2) and (2, 1) are included


def load(name: str) -> Data:
    """Load a problem by name, such as bqp50-1."""
    file, _, number = name.partition("-")
    problems = load_file(file)
    if not number.isdigit() or not 1 <= int(number) <= len(problems):
        raise ValueError(f"Use a name from {file}-1 to {file}-{len(problems)}")
    return problems[int(number) - 1]


def load_file(file: str) -> list[Data]:
    """Load all problems in a file, such as bqp50."""
    path = instances.locate(HERE, file)
    with gzip.open(path, "rt") if path.suffix == ".gz" else path.open() as text:
        numbers = np.array(text.read().split(), dtype=int)

    count, position = numbers[0], 1
    problems = []
    for _ in range(count):
        n, nonzeros = numbers[position : position + 2]
        start, position = position + 2, position + 2 + 3 * nonzeros
        values = pd.DataFrame(
            numbers[start:position].reshape(-1, 3), columns=["item", "other", "value"]
        )
        if (values["item"] > values["other"]).any():
            raise ValueError(f"{file} lists a pair in the wrong order")

        # The matrix is symmetric, and the file has only one half of it.
        half = values[values["item"] < values["other"]]
        mirrored = half.rename(columns={"item": "other", "other": "item"})
        values = pd.concat([values, mirrored], ignore_index=True)
        problems.append(Data(items=list(range(1, n + 1)), values=values))
    if position != len(numbers):
        raise ValueError(f"{file} has more numbers than expected")
    return problems


if __name__ == "__main__":
    # Read every file once, to check that the parser handles all of them.
    for file in instances.names(HERE):
        for number, data in enumerate(load_file(file), start=1):
            print(f"{file}-{number}", len(data.items), len(data.values))
