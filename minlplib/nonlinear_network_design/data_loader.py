"""Data of the nonlinear network design problem.

Each instance has two files. The one with the ending `.dmx` has the network in the
DIMACS format:

- `p min`: number of nodes and arcs
- `n`: a node and its supply, or its demand as a negative number
- `a`: start, end, least flow, capacity and unit cost of an arc

The one with the ending `.qfc` has the number of arcs, the fixed cost of each arc and
the quadratic cost of each arc.

The instance example is a small one that we made up.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common.instances import locate, names

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    supply: pd.Series  # of each node, negative for a demand
    arcs: pd.DataFrame  # start, end, capacity and three costs


def load(name: str = "example") -> Data:
    path = HERE / "data" / "example.dmx" if name == "example" else locate(HERE, name)
    lines = [line.split() for line in path.read_text().splitlines() if line]
    supplies = {f"node-{row[1]}": float(row[2]) for row in lines if row[0] == "n"}
    arcs = pd.DataFrame(
        [
            (f"node-{start}", f"node-{end}", float(least), float(most), float(cost))
            for letter, start, end, least, most, cost in (
                row for row in lines if row[0] == "a"
            )
        ],
        columns=["start", "end", "least", "capacity", "unit_cost"],
    )
    count, *costs = map(float, path.with_suffix(".qfc").read_text().split())
    if count != len(arcs) or len(costs) != 2 * len(arcs):
        raise ValueError(f"The two files of {name} have different arcs")
    if arcs["least"].any():
        raise ValueError(f"{name} has arcs with a least flow")
    arcs["fixed_cost"] = costs[: len(arcs)]
    arcs["square_cost"] = costs[len(arcs) :]
    arcs.index = pd.Index([f"arc-{number}" for number in range(1, len(arcs) + 1)])

    # In some files, arcs end in a node 0 that isn't one of the counted nodes. It has no
    # supply or demand and no arc leaves it, so nothing can flow there.
    [count] = (int(row[2]) for row in lines if row[0] == "p")
    nodes = [f"node-{number}" for number in range(1, count + 1)]
    if (arcs["end"] == "node-0").any():
        nodes.insert(0, "node-0")
    supply = pd.Series({node: supplies.get(node, 0) for node in nodes})
    return Data(supply, arcs.drop(columns="least"))


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in names(HERE):
        data = load(name)
        print(name, len(data.supply), len(data.arcs), data.supply.sum())
