"""Read OR-Library set covering and set partitioning files.

Both problems choose columns so that every row is covered. The files have two layouts:
by row, which lists the columns that cover each row, and by column, which lists the rows
that each column covers.
"""

import gzip
from collections.abc import Iterator
from dataclasses import dataclass
from itertools import islice
from pathlib import Path

import pandas as pd


@dataclass(frozen=True)
class Instance:
    rows: list[int]
    costs: pd.DataFrame  # column, cost
    covers: pd.DataFrame  # row, column: the column covers the row


def read(path: Path, by_column: bool = False) -> Instance:
    """Read a file, which can be compressed. By default, its layout is by row."""
    with gzip.open(path, "rt") if path.suffix == ".gz" else path.open() as file:
        numbers = (int(number) for line in file for number in line.split())
        m, n = next(numbers), next(numbers)
        costs, covers = (_by_column if by_column else _by_row)(numbers, m, n)
        if next(numbers, None) is not None:
            raise ValueError(f"{path.name} has more numbers than its header says")

    if len(costs) != n or not all(1 <= row <= m for row, _ in covers):
        raise ValueError(f"{path.name} doesn't match its header")
    return Instance(
        rows=list(range(1, m + 1)),
        costs=pd.DataFrame(costs, columns=["column", "cost"]),
        covers=pd.DataFrame(covers, columns=["row", "column"]),
    )


def _by_row(numbers: Iterator[int], m: int, n: int) -> tuple[list, list]:
    """Read all costs, then for each row the columns that cover it."""
    costs = list(enumerate(islice(numbers, n), start=1))
    covers = [
        (row, column)
        for row in range(1, m + 1)
        for column in islice(numbers, next(numbers))
    ]
    return costs, covers


def _by_column(numbers: Iterator[int], m: int, n: int) -> tuple[list, list]:
    """Read for each column its cost and the rows that it covers."""
    costs, covers = [], []
    for column in range(1, n + 1):
        costs.append((column, next(numbers)))
        covers.extend((row, column) for row in islice(numbers, next(numbers)))
    return costs, covers
