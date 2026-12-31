"""Load OR-Library set covering instances."""

from pathlib import Path

from common import instances
from common.set_covering import Instance, read

HERE = Path(__file__).parent


def load(name: str) -> Instance:
    """Load an instance by name, such as scp41."""
    # The rail files list the rows of each column. The others list the columns of each
    # row.
    return read(instances.locate(HERE, name), by_column=name.startswith("rail"))


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, len(data.rows), len(data.costs), len(data.covers))
