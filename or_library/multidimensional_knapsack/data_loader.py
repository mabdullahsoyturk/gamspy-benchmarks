"""Read OR-Library multidimensional knapsack files into DataFrames.

Each file contains several problems. A name such as mknap1-2 stands for the second
problem in the file mknap1. The problems in mknap2 have names, such as mknap2-WEING1.
"""

import gzip
import re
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


def load(name: str) -> Data:
    """Load a problem by name, such as mknap1-1."""
    file, _, problem = name.partition("-")
    problems = load_file(file)
    if problem not in problems:
        raise ValueError(f"Use {file}- and one of these: {', '.join(problems)}")
    return problems[problem]


def load_file(file: str) -> dict[str, Data]:
    """Load all problems in a file, such as mknap1."""
    path = instances.locate(HERE, file)
    with gzip.open(path, "rt") if path.suffix == ".gz" else path.open() as stream:
        text = stream.read()
    return _read_named(text) if file == "mknap2" else _read_numbered(text)


def _read_numbered(text: str) -> dict[str, Data]:
    """Read the format of all files except mknap2."""
    numbers = np.array(text.split(), dtype=float)
    problems = {}
    position = 1
    for number in range(1, int(numbers[0]) + 1):
        # The third number is the optimal value, or zero if it isn't known.
        n, m = numbers[position : position + 2].astype(int)
        start, position = position + 3, position + 3 + n + m * n + m
        profits, usage, capacities = np.split(numbers[start:position], [n, n + m * n])
        problems[str(number)] = _make_data(profits, capacities, usage)
    if position != len(numbers):
        raise ValueError("The file has more numbers than expected")
    return problems


def _read_named(text: str) -> dict[str, Data]:
    """Read the format of mknap2, in which each problem starts with its name."""
    problems = {}
    for section in re.split(r"\bproblem (?=\w+\.DAT)", text)[1:]:
        name, _, rest = section.partition(".DAT")
        numbers = np.array(re.findall(r"\d+", rest), dtype=float)
        m, n = numbers[:2].astype(int)
        # The last number is the optimal value.
        if len(numbers) != 2 + n + m + m * n + 1:
            raise ValueError(f"{name} has more or fewer numbers than expected")
        profits, capacities, usage = np.split(numbers[2:-1], [n, n + m])
        problems[name] = _make_data(profits, capacities, usage)
    return problems


def _make_data(profits: np.ndarray, capacities: np.ndarray, usage: np.ndarray) -> Data:
    m, n = len(capacities), len(profits)
    resource, item = np.indices((m, n)).reshape(2, -1) + 1
    return Data(
        profits=pd.DataFrame({"item": range(1, n + 1), "profit": profits}),
        capacities=pd.DataFrame({"resource": range(1, m + 1), "capacity": capacities}),
        usage=pd.DataFrame({"resource": resource, "item": item, "amount": usage}),
    )


if __name__ == "__main__":
    # Read every file once, to check that the parser handles all of them.
    for file in instances.names(HERE):
        for problem, data in load_file(file).items():
            print(f"{file}-{problem}", len(data.profits), len(data.capacities))
