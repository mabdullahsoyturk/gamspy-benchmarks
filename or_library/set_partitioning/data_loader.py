"""Load OR-Library set partitioning instances."""

from pathlib import Path

from common import instances
from common.set_covering import Instance, read

HERE = Path(__file__).parent


def load(name: str) -> Instance:
    """Load an instance by name, such as sppnw41."""
    # The scp files come from set covering and list the columns of each row. The others
    # list the rows of each column.
    return read(instances.locate(HERE, name), by_column=not name.startswith("scp"))


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, len(data.rows), len(data.costs), len(data.covers))
