"""Read OR-Library corporate structuring problems into DataFrames."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent
RULES = {1: "exemption", 2: "deduction", 3: "credit by source", 4: "worldwide credit"}


@dataclass(frozen=True)
class Data:
    target: int  # country of the parent company
    countries: pd.DataFrame  # country, rule, foreign_rate, domestic_rate, profit
    withholding: pd.DataFrame  # start, end, rate


def load(name: str) -> Data:
    """Load a problem by name, such as tax1."""
    return parse(instances.locate(HERE, name).read_text())


def parse(text: str) -> Data:
    size, target, *words = text.split()
    size = int(size)
    if len(words) != 4 * size + size * size:
        raise ValueError("The file doesn't have the expected number of values.")
    countries = pd.DataFrame(
        [
            (k + 1, RULES[int(words[4 * k])], *map(float, words[4 * k + 1 : 4 * k + 4]))
            for k in range(size)
        ],
        columns=["country", "rule", "foreign_rate", "domestic_rate", "profit"],
    )
    rates = map(float, words[4 * size :])
    withholding = pd.DataFrame(
        [(i + 1, j + 1, next(rates)) for i in range(size) for j in range(size)],
        columns=["start", "end", "rate"],
    )
    return Data(int(target), countries, withholding)


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, len(data.countries), data.target, data.countries["profit"].sum())
