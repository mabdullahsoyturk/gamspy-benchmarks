"""Read OR-Library assignment files into DataFrames."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    items: list[int]
    costs: pd.DataFrame  # item, target, cost: only assignments that are allowed


def load(name: str) -> Data:
    """Load an instance by name, such as assign100."""
    numbers = [int(x) for x in instances.locate(HERE, name).read_text().split()]
    n, *entries = numbers
    if name.startswith("assignp"):
        # These files list only the allowed assignments: item, target, cost.
        costs = np.array(entries).reshape(-1, 3)
    else:
        # These files list all costs, item by item.
        item, target = np.indices((n, n)).reshape(2, -1) + 1
        costs = np.column_stack([item, target, entries])
    return Data(
        items=list(range(1, n + 1)),
        costs=pd.DataFrame(costs, columns=["item", "target", "cost"]),
    )


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, len(data.items), len(data.costs))
