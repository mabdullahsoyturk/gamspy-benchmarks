"""Read the OR-Library capacitated p-median file into DataFrames.

The file contains 20 problems. A name such as pmedcap1-7 stands for problem 7.
"""

import math
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    p: int  # number of medians
    capacity: int  # of each median
    best_known: int  # best objective in the paper that the problems come from
    customers: pd.DataFrame  # customer, x, y, demand
    distances: pd.DataFrame  # customer, median, distance


def load(name: str) -> Data:
    """Load a problem by name, such as pmedcap1-7."""
    file, _, number = name.partition("-")
    problems = load_file(file)
    if number not in problems:
        raise ValueError(f"Use {file}-1 to {file}-{len(problems)}")
    return problems[number]


def load_file(file: str) -> dict[str, Data]:
    """Load all problems in a file, such as pmedcap1."""
    text = instances.locate(HERE, file).read_text()
    rows = [[int(word) for word in line.split()] for line in text.splitlines()]
    rows = [row for row in rows if row]
    problems = {}
    start = 1  # the first row has the number of problems
    while start < len(rows):
        [number, best_known], [n, p, capacity] = rows[start : start + 2]
        customers = pd.DataFrame(
            rows[start + 2 : start + 2 + n], columns=["customer", "x", "y", "demand"]
        )
        if customers["customer"].tolist() != list(range(1, n + 1)):
            raise ValueError(f"Problem {number} doesn't have customers 1 to {n}")
        problems[str(number)] = Data(
            p, capacity, best_known, customers, find_distances(customers)
        )
        start += 2 + n
    if len(problems) != rows[0][0]:
        raise ValueError(f"{file} has {len(problems)} problems instead of {rows[0][0]}")
    return problems


def find_distances(customers: pd.DataFrame) -> pd.DataFrame:
    """Return the straight distance between all customers, rounded down."""
    points = list(customers[["customer", "x", "y"]].itertuples(index=False, name=None))
    return pd.DataFrame(
        [
            (i, j, math.isqrt((xi - xj) ** 2 + (yi - yj) ** 2))
            for i, xi, yi in points
            for j, xj, yj in points
        ],
        columns=["customer", "median", "distance"],
    )


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for file in instances.names(HERE):
        for number, data in load_file(file).items():
            print(f"{file}-{number}", len(data.customers), data.p, data.best_known)
