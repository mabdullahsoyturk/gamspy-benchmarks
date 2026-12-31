"""Data of the recursive circle packing problem.

The first line of a file is its name. The second one has the number of ring types and
the width and height of a rectangle. Each other line is a type of ring, with the number
of rings, the inner radius and the outer radius.
The instance example is a small one that we made up.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common.instances import locate, names

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    width: float
    height: float
    types: pd.DataFrame  # columns count, inner, outer


def load(name: str = "example") -> Data:
    path = HERE / "data" / "example.rpa" if name == "example" else locate(HERE, name)
    lines = path.read_text().splitlines()
    count, width, height = lines[1].split()
    rows = [line.split() for line in lines[2:] if line.strip()]
    if len(rows) != int(count):
        raise ValueError(f"{name} has {len(rows)} types of rings, not {count}")
    types = pd.DataFrame(
        rows,
        index=[f"type-{number}" for number in range(1, len(rows) + 1)],
        columns=["count", "inner", "outer"],
    ).astype({"count": int, "inner": float, "outer": float})
    return Data(float(width), float(height), types)


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in names(HERE):
        print(name, len(load(name).types))
