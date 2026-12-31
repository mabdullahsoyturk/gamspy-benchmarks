"""Read OR-Library crew scheduling files into DataFrames."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    time_limit: int  # longest time between the first start and last finish of a crew
    tasks: pd.DataFrame  # task, start, finish
    transitions: pd.DataFrame  # task, next, cost: which task can follow which


def load(name: str) -> Data:
    """Load an instance by name, such as csp50."""
    numbers = np.array(instances.locate(HERE, name).read_text().split(), dtype=int)
    count, time_limit = numbers[:2]
    end = 2 + 2 * count

    tasks = pd.DataFrame(numbers[2:end].reshape(-1, 2), columns=["start", "finish"])
    tasks.insert(0, "task", range(1, count + 1))
    return Data(
        time_limit=int(time_limit),
        tasks=tasks,
        transitions=pd.DataFrame(
            numbers[end:].reshape(-1, 3), columns=["task", "next", "cost"]
        ),
    )


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, len(data.tasks), data.time_limit, len(data.transitions))
