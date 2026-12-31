"""Data of the sensor placement problem.

A file has the number of sensors, the fixed cost of each sensor and the energy cost of
each sensor. The instance example is a small one that we made up.
"""

from pathlib import Path

import pandas as pd

from common.instances import locate, names

HERE = Path(__file__).parent


def load(name: str = "example") -> pd.DataFrame:
    """Return the costs of each sensor, with the columns `fixed` and `energy`."""
    path = HERE / "data" / "example.rdr" if name == "example" else locate(HERE, name)
    count, *costs = map(float, path.read_text().split())
    count = int(count)
    if len(costs) != 2 * count:
        raise ValueError(f"{name} doesn't have two costs for each of {count} sensors")
    return pd.DataFrame(
        {"fixed": costs[:count], "energy": costs[count:]},
        index=[f"sensor-{number}" for number in range(1, count + 1)],
    )


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in names(HERE):
        print(name, len(load(name)))
