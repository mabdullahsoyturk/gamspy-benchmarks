"""Read OR-Library concave-cost network flow problems into DataFrames.

A name such as CCNFP10g1a-1 stands for the file CCNFP10g1a with the cost function 1.
"""

import re
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

from common import instances

HERE = Path(__file__).parent
MISSING = 50_000_000  # b of an arc that doesn't exist


@dataclass(frozen=True)
class Data:
    demand: pd.DataFrame  # node, demand: only customers
    source: int
    arcs: pd.DataFrame  # start, end, a, b, c: the cost of a flow x is -axx + bx + c


def load(name: str) -> Data:
    """Load a problem by name, such as CCNFP10g1a-1."""
    file, _, function = name.rpartition("-")
    with ZipFile(instances.locate(HERE, "CCNFPALL")) as archive:
        paths = {Path(path).stem: path for path in archive.namelist()}
        if file not in paths or function not in ("1", "2", "3"):
            raise ValueError("Use a name such as CCNFP10g1a-1, for cost function 1")
        return parse(archive.read(paths[file]).decode(), int(function))


def names() -> list[str]:
    """Return the names of all files."""
    with ZipFile(instances.locate(HERE, "CCNFPALL")) as archive:
        found = [Path(path).stem for path in archive.namelist()]
    return sorted(found, key=lambda name: [int(n) for n in re.findall(r"\d+", name)])


def parse(text: str, function: int) -> Data:
    # There is a title before each of the three parts of the costs.
    demand, a, b, c = map(read_numbers, re.split(r".*Component.*\n", text))
    # CCNFP19g1a doesn't have the number of nodes, so we get it from the costs.
    size = next(n for n in range(2, len(a) + 2) if n * (n - 1) >= len(a))
    customers = size - 1
    # CCNFP30g4a has other numbers after the costs.
    c = c[: size * customers]
    if len(demand) not in (customers, size) or not len(a) == len(b) == len(c):
        raise ValueError("The parts of the file have different sizes")
    if len(a) != size * customers or len(demand) == size != demand[0]:
        raise ValueError("The numbers of nodes and costs don't match")
    if min(demand[-customers:]) <= 0:
        raise ValueError("Each demand must be positive")
    rows = [
        # Function 2 has no fixed cost, and function 3 has no quadratic part.
        (
            start,
            end,
            a[k] if function != 3 else 0,
            b[k],
            c[k] if function != 2 else 0,
        )
        for k, (start, end) in enumerate(
            (start, end)
            for start in range(1, size + 1)
            for end in range(1, customers + 1)
        )
        if start != end and b[k] != MISSING
    ]
    return Data(
        pd.DataFrame(
            enumerate(demand[-customers:], start=1), columns=["node", "demand"]
        ),
        size,
        pd.DataFrame(rows, columns=["start", "end", "a", "b", "c"]),
    )


def read_numbers(text: str) -> list[int]:
    """Return all numbers on lines that have no words."""
    lines = [line for line in text.splitlines() if not re.search("[A-Za-z]", line)]
    return [int(float(word)) for line in lines for word in line.split()]


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for file in names():
        data = load(f"{file}-1")
        print(file, data.source, data.demand["demand"].sum(), len(data.arcs))
