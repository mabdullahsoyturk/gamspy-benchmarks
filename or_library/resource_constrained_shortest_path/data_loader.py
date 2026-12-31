"""Read OR-Library resource-constrained shortest path problems into DataFrames."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    nodes: int  # the path goes from node 1 to the last node
    arcs: pd.DataFrame  # start, end, cost
    needs: pd.DataFrame  # start, end, resource, amount
    limits: pd.DataFrame  # resource, limit


def load(name: str) -> Data:
    """Load a problem by name, such as rcsp1."""
    return parse(instances.locate(HERE, name).read_text())


def parse(text: str) -> Data:
    nodes, arcs, resources, *numbers = (int(word) for word in text.split())
    width = resources + 3
    skipped = resources * (nodes + 2)
    rows = [
        numbers[k : k + width] for k in range(skipped, skipped + arcs * width, width)
    ]
    if len(numbers) != skipped + arcs * width:
        raise ValueError("The file doesn't match its header")
    # The format has lower limits and needs of the nodes, but no problem uses them.
    # With lower limits, the model would also need a rule against circles.
    if any(numbers[:resources]) or any(numbers[2 * resources : skipped]):
        raise ValueError("Lower limits and needs of nodes aren't supported")
    if any(min(row[2:]) < 0 for row in rows):
        raise ValueError("Costs and needs can't be negative")
    return Data(
        nodes,
        pd.DataFrame([row[:3] for row in rows], columns=["start", "end", "cost"]),
        pd.DataFrame(
            [
                (row[0], row[1], resource, amount)
                for row in rows
                for resource, amount in enumerate(row[3:], start=1)
            ],
            columns=["start", "end", "resource", "amount"],
        ),
        pd.DataFrame(
            enumerate(numbers[resources : 2 * resources], start=1),
            columns=["resource", "limit"],
        ),
    )


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, data.nodes, len(data.arcs), data.limits["limit"].tolist())
