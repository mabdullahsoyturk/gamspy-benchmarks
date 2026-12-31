"""Read OR-Library multi-demand multidimensional knapsack files into DataFrames.

Each file contains 90 problems. A name such as mdmkp_ct1-3 stands for the third problem
in the file mdmkp_ct1.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    profits: pd.DataFrame  # item, profit
    capacities: pd.DataFrame  # resource, capacity
    usage: pd.DataFrame  # resource, item, amount
    demands: pd.DataFrame  # target, demand
    contribution: pd.DataFrame  # target, item, amount


def load(name: str) -> Data:
    """Load a problem by name, such as mdmkp_ct1-3."""
    file, _, number = name.partition("-")
    problems = load_file(file)
    if not number.isdigit() or not 1 <= int(number) <= len(problems):
        raise ValueError(f"Use a name from {file}-1 to {file}-{len(problems)}")
    return problems[int(number) - 1]


def load_file(file: str) -> list[Data]:
    """Load all problems in a file, such as mdmkp_ct1."""
    text = instances.locate(HERE, file).read_text()
    numbers = np.array(text.split(), dtype=int)

    problems = []
    position = 1
    for _ in range(numbers[0]):
        n, m = numbers[position : position + 2]
        sizes = [m * n, m, m * n, m, 6 * n]
        start, position = position + 2, position + 2 + sum(sizes)
        usage, capacities, contribution, demands, profits = np.split(
            numbers[start:position], np.cumsum(sizes)[:-1]
        )
        # The file combines six problems: two types of profits, each with one demand,
        # with half of the demands and with all of them.
        for row, profit in enumerate(profits.reshape(6, n)):
            q = [1, m // 2, m][row % 3]
            problems.append(
                Data(
                    profits=pd.DataFrame({"item": range(1, n + 1), "profit": profit}),
                    capacities=pd.DataFrame(
                        {"resource": range(1, m + 1), "capacity": capacities}
                    ),
                    usage=_make_table("resource", usage, n),
                    demands=pd.DataFrame(
                        {"target": range(1, q + 1), "demand": demands[:q]}
                    ),
                    contribution=_make_table("target", contribution[: q * n], n),
                )
            )
    if position != len(numbers):
        raise ValueError(f"{file} has more numbers than expected")
    return problems


def _make_table(row_name: str, amounts: np.ndarray, items: int) -> pd.DataFrame:
    """Turn a list of rows, each with a number per item, into a DataFrame."""
    row, item = np.indices((len(amounts) // items, items)).reshape(2, -1) + 1
    return pd.DataFrame({row_name: row, "item": item, "amount": amounts})


if __name__ == "__main__":
    # Read every file once, to check that the parser handles all of them.
    for file in instances.names(HERE):
        for number, data in enumerate(load_file(file), start=1):
            size = len(data.profits), len(data.capacities), len(data.demands)
            print(f"{file}-{number}", *size)
