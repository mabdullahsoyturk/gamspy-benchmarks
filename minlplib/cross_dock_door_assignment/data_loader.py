"""Data of the cross-dock door assignment problem.

A file has these numbers:

- number of origins, strip doors, stack doors and destinations
- goods from each origin to each destination
- distance from each strip door to each stack door
- all goods of each origin, and the capacity of each strip door
- all goods of each destination, and the capacity of each stack door

The instance example is a small one that we made up. The others are in one archive.
"""

from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd

from common.instances import locate

HERE = Path(__file__).parent
ARCHIVE = "instances"


@dataclass(frozen=True)
class Data:
    goods: pd.DataFrame  # one row for each origin, one column for each destination
    distance: (
        pd.DataFrame
    )  # one row for each strip door, one column for each stack door
    strip_capacity: pd.Series
    stack_capacity: pd.Series


def load(name: str = "example") -> Data:
    if name == "example":
        text = (HERE / "data" / "example.txt").read_text()
    else:
        with ZipFile(locate(HERE, ARCHIVE)) as archive:
            text = archive.read(f"Instances/{name}.txt").decode()
    numbers = np.array(text.split(), dtype=float)
    counts, rest = numbers[:4].astype(int), numbers[4:]
    origins, strip_doors, stack_doors, destinations = (
        [f"{kind}-{number}" for number in range(1, count + 1)]
        for kind, count in zip(
            ("origin", "strip", "stack", "destination"), counts, strict=True
        )
    )
    sizes = [
        len(origins) * len(destinations),
        len(strip_doors) * len(stack_doors),
        len(origins),
        len(strip_doors),
        len(destinations),
        len(stack_doors),
    ]
    if len(rest) != sum(sizes):
        raise ValueError(f"{name} doesn't have {sum(sizes)} numbers after the first 4")
    goods, distance, sent, strip, received, stack = np.split(
        rest, np.cumsum(sizes)[:-1]
    )
    goods = pd.DataFrame(
        goods.reshape(len(origins), -1), index=origins, columns=destinations
    )
    if (goods.sum(axis=1) != sent).any() or (goods.sum() != received).any():
        raise ValueError(f"The sums of the goods in {name} are wrong")
    return Data(
        goods=goods,
        distance=pd.DataFrame(
            distance.reshape(len(strip_doors), -1),
            index=strip_doors,
            columns=stack_doors,
        ),
        strip_capacity=pd.Series(strip, index=strip_doors),
        stack_capacity=pd.Series(stack, index=stack_doors),
    )


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    with ZipFile(locate(HERE, ARCHIVE)) as archive:
        files = [Path(name).stem for name in archive.namelist()]
    for name in sorted(files):
        print(name, load(name).goods.shape)
