"""Read OR-Library equitable partitioning files into DataFrames."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    people: list[int]
    attributes: list[int]
    values: pd.DataFrame  # person, attribute, value


def load(name: str) -> Data:
    """Load an instance by name, such as epprandom1."""
    # The file has a row for each person and a column for each attribute.
    table = np.loadtxt(instances.locate(HERE, name), dtype=int)
    person, attribute = np.indices(table.shape) + 1
    return Data(
        people=list(range(1, table.shape[0] + 1)),
        attributes=list(range(1, table.shape[1] + 1)),
        values=pd.DataFrame(
            {
                "person": person.ravel(),
                "attribute": attribute.ravel(),
                "value": table.ravel(),
            }
        ),
    )


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, len(data.people), len(data.attributes))
