"""Data of the radio link frequency assignment problem.

Each instance is a folder with these files:

- `var.txt`: links and the number of their list of frequencies
- `dom.txt`: number, length and entries of each list of frequencies
- `ctr.txt`: limits, with two links, a letter, `=` or `>`, a distance and a class
- `cst.txt`: cost of a violated limit for each class, as text

Links come in pairs, one for each direction. The distance of their frequencies is fixed.

The instance example is a small one that we made up. The others are in one archive.
"""

import re
import tarfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from common.instances import locate

HERE = Path(__file__).parent
ARCHIVE = "FullRLFAP"


@dataclass(frozen=True)
class Data:
    # Possible frequencies of each pair of links, one column for each link of the pair
    choices: dict[str, pd.DataFrame]
    limits: pd.DataFrame  # two links, the distance and the cost if it is violated


def read_files(name: str) -> dict[str, str]:
    """Return the text of the four files of an instance."""
    files = ("var", "dom", "ctr", "cst")
    if name == "example":
        folder = HERE / "data" / name
        return {file: (folder / f"{file}.txt").read_text() for file in files}
    folder = f"{ARCHIVE}/SUBCELAR6/{name}"
    with tarfile.open(locate(HERE, ARCHIVE)) as archive:
        return {
            file: archive.extractfile(f"{folder}/{file}.txt").read().decode()
            for file in files
        }


def load(name: str = "example") -> Data:
    texts = read_files(name)
    rows = {
        file: [line.split() for line in texts[file].splitlines()]
        for file in ("var", "dom", "ctr")
    }
    lists = {row[0]: [int(entry) for entry in row[2:]] for row in rows["dom"] if row}
    frequencies = {row[0]: lists[row[1]] for row in rows["var"] if row}
    costs = {
        number: int(cost)
        for number, cost in re.findall(r"a(\d) = +(\d+)", texts["cst"])
    }

    choices, limits = {}, []
    for first, second, _, sign, distance, number in filter(None, rows["ctr"]):
        if sign == "=":
            both = [
                (one, two)
                for one in frequencies[first]
                for two in frequencies[second]
                if abs(one - two) == int(distance)
            ]
            choices[f"{first}-{second}"] = pd.DataFrame(both, columns=[first, second])
        else:
            limits.append((first, second, int(distance), costs[number]))
    return Data(
        choices, pd.DataFrame(limits, columns=["first", "second", "distance", "cost"])
    )


def compute_costs(data: Data) -> dict[tuple[str, str], np.ndarray]:
    """Return the cost of each combination of choices for two pairs of links."""
    pair_of = {link: pair for pair, both in data.choices.items() for link in both}
    order = list(data.choices)
    costs = {}
    for first, second, distance, cost in data.limits.itertuples(index=False):
        if order.index(pair_of[first]) > order.index(pair_of[second]):
            first, second = second, first
        pairs = pair_of[first], pair_of[second]
        assert pairs[0] != pairs[1]
        one, two = (
            data.choices[pair][link].to_numpy()
            for pair, link in zip(pairs, (first, second), strict=True)
        )
        violated = np.abs(one[:, None] - two[None, :]) <= distance
        costs[pairs] = costs.get(pairs, 0) + cost * violated
    return costs
