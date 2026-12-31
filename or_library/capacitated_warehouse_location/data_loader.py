"""Read OR-Library warehouse location files into DataFrames."""

from pathlib import Path

from common import instances, warehouse_location
from common.warehouse_location import Instance

HERE = Path(__file__).parent

# These files each stand for four problems, with different capacities. The files don't
# contain the capacities. They are in OR-Library's list of optimal values.
CAPACITIES = {
    "capa": (8000, 10000, 12000, 14000),
    "capb": (5000, 6000, 7000, 8000),
    "capc": (5000, 5750, 6500, 7250),
}


def load(name: str) -> Instance:
    """Load an instance by name, such as cap41 or capa-8000."""
    file, _, capacity = name.partition("-")
    if file not in CAPACITIES:
        return warehouse_location.read(instances.locate(HERE, name))
    if capacity not in map(str, CAPACITIES[file]):
        names = ", ".join(f"{file}-{value}" for value in CAPACITIES[file])
        raise ValueError(f"Use one of these: {names}")
    return warehouse_location.read(instances.locate(HERE, file), float(capacity))


def names() -> list[str]:
    """Return the names of all instances."""
    found = []
    for file in instances.names(HERE):
        capacities = CAPACITIES.get(file)
        found += [f"{file}-{value}" for value in capacities] if capacities else [file]
    return found


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in names():
        data = load(name)
        print(name, len(data.warehouses), len(data.customers))
