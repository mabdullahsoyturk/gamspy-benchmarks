"""Read OR-Library lot streaming problems into DataFrames.

All problems are in one zip archive. A name such as LS_prob-2_3_1-4 stands for the
problem 2_3_1 in the archive, with four sublots for each product.
"""

from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    sublots: int  # number of sublots of each product
    products: pd.DataFrame  # product, items
    machines: list[int]  # in the order in which every item uses them
    times: pd.DataFrame  # product, machine, time: for one item


def load(name: str) -> Data:
    """Load a problem by name, such as LS_prob-2_3_1-4."""
    file, *rest = name.split("-")
    problems = names(file)
    if len(rest) != 2 or rest[0] not in problems or not rest[1].isdigit():
        raise ValueError(f"Use a name such as {file}-2_3_1-4, for four sublots")
    problem, sublots = rest
    if int(sublots) < 1:
        raise ValueError("Each product needs at least one sublot")

    with ZipFile(instances.locate(HERE, file)) as archive:
        words = archive.read(f"{problem}.MF").split()
    j, m, _, *numbers = map(int, words)
    # Each product has its times and its number of items. After that, there are setup
    # times between products. The published results don't use them, and neither do we.
    if len(numbers) != j * (m + 1) + j * j:
        raise ValueError(f"{problem} doesn't match its header")
    rows = [numbers[i * (m + 1) : (i + 1) * (m + 1)] for i in range(j)]
    return Data(
        int(sublots),
        pd.DataFrame(
            [(product, row[-1]) for product, row in enumerate(rows, start=1)],
            columns=["product", "items"],
        ),
        list(range(1, m + 1)),
        pd.DataFrame(
            [
                (product, machine, time)
                for product, row in enumerate(rows, start=1)
                for machine, time in enumerate(row[:-1], start=1)
            ],
            columns=["product", "machine", "time"],
        ),
    )


def names(file: str) -> list[str]:
    """Return the names of all problems in an archive."""
    with ZipFile(instances.locate(HERE, file)) as archive:
        found = [Path(name).stem for name in archive.namelist()]
    return sorted(found, key=lambda name: [int(part) for part in name.split("_")])


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for file in instances.names(HERE):
        for problem in names(file):
            data = load(f"{file}-{problem}-1")
            print(problem, len(data.products), len(data.machines))
