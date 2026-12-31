"""Read OR-Library generalized assignment files into DataFrames.

Each file contains several problems. A name such as gap1-2 stands for the second problem
in the file gap1.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    maximize: bool  # the values are profits, not costs
    jobs: list[int]
    capacity: pd.DataFrame  # agent, capacity
    values: pd.DataFrame  # agent, job, value: profit or cost of the assignment
    usage: pd.DataFrame  # agent, job, amount: capacity that the job takes


def load(name: str) -> Data:
    """Load a problem by name, such as gap1-1."""
    file, _, number = name.partition("-")
    problems = load_file(file)
    if not number.isdigit() or not 1 <= int(number) <= len(problems):
        raise ValueError(f"Use a name from {file}-1 to {file}-{len(problems)}")
    return problems[int(number) - 1]


def load_file(file: str) -> list[Data]:
    """Load all problems in a file, such as gap1."""
    text = instances.locate(HERE, file).read_text()
    numbers = np.array(text.split(), dtype=int)
    count, position = numbers[0], 1

    problems = []
    for _ in range(count):
        m, n = numbers[position : position + 2]
        values, usage, capacity = np.split(
            numbers[position + 2 : position + 2 + 2 * m * n + m], [m * n, 2 * m * n]
        )
        position += 2 + 2 * m * n + m
        agent, job = np.indices((m, n)).reshape(2, -1) + 1
        problems.append(
            Data(
                # OR-Library gives profits in gap1 to gap12 and costs in gapa to gapd.
                maximize=file.removeprefix("gap").isdigit(),
                jobs=list(range(1, n + 1)),
                capacity=pd.DataFrame({"agent": range(1, m + 1), "capacity": capacity}),
                values=pd.DataFrame({"agent": agent, "job": job, "value": values}),
                usage=pd.DataFrame({"agent": agent, "job": job, "amount": usage}),
            )
        )
    if position != len(numbers):
        raise ValueError(f"{file} has more numbers than expected")
    return problems


if __name__ == "__main__":
    # Read every file once, to check that the parser handles all of them.
    for file in instances.names(HERE):
        for number, data in enumerate(load_file(file), start=1):
            print(f"{file}-{number}", len(data.capacity), len(data.jobs))
