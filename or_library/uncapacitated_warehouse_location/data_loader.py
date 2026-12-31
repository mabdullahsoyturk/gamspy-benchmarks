"""Read OR-Library warehouse location files into DataFrames.

The files also have a place for capacities, which this problem ignores.
"""

from pathlib import Path

from common import instances, warehouse_location
from common.warehouse_location import Instance

HERE = Path(__file__).parent


def load(name: str) -> Instance:
    """Load an instance by name, such as cap71."""
    return warehouse_location.read(instances.locate(HERE, name))


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, len(data.warehouses), len(data.customers))
