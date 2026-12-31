"""Read lot sizing problems of Trigeiro, Thomas and McClain into DataFrames.

The problem example is a small one that we made up, in the same format.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent
COLUMNS = ["unit_time", "holding_cost", "setup_time", "setup_cost"]
# A line has the demand of at most 15 products. The others follow in a second table.
WIDTH = 15


@dataclass(frozen=True)
class Data:
    capacity: float  # machine time in each period
    products: pd.DataFrame  # product, unit_time, holding_cost, setup_time, setup_cost
    demand: pd.DataFrame  # product, period, demand


def load(name: str) -> Data:
    """Load a problem by name, such as X11117A."""
    if name == "example":
        path = HERE / "data" / "example.dat"
    else:
        path = instances.locate(HERE, name)
    return parse(path.read_text())


def parse(text: str) -> Data:
    lines = [line.split() for line in text.splitlines() if line.strip()]
    # The second line is a production cost for each unit of any product. The best plan
    # makes exactly what is needed, so this only adds a constant to its cost, and the
    # model leaves it out.
    (products, periods), _, (capacity,), *lines = lines
    size, length = int(products), int(periods)
    products = pd.DataFrame(
        [(k + 1, *map(float, lines[k])) for k in range(size)],
        columns=["product", *COLUMNS],
    )
    lines = lines[size:]
    demand = []
    for start in range(0, size, WIDTH):
        count = min(WIDTH, size - start)
        for period in range(1, length + 1):
            line = lines.pop(0)
            if len(line) != count:
                raise ValueError("A line of the demand has the wrong length.")
            demand += [
                (start + k + 1, period, float(value)) for k, value in enumerate(line)
            ]
    # The rest of the file only explains the columns.
    return Data(
        float(capacity),
        products,
        pd.DataFrame(demand, columns=["product", "period", "demand"]),
    )


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        total, periods = data.demand["demand"].sum(), data.demand["period"].max()
        print(name, len(data.products), periods, data.capacity, total)
