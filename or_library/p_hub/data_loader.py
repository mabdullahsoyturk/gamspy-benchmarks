"""Read OR-Library p-hub files into DataFrames.

A file has one large network with 200 nodes. Smaller problems are made by combining
nodes that are close to each other, as the C program in the file does it. A name such as
phub3-20-4 stands for 20 nodes and 4 hubs, made from the file phub3.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from common import instances

HERE = Path(__file__).parent
ROWS = 5  # the area is divided into this many rows of boxes


@dataclass(frozen=True)
class Data:
    p: int  # number of hubs
    # Cost for each unit of flow and distance: from a node to a hub, between hubs, and
    # from a hub to a node
    collection_cost: float
    transfer_cost: float
    distribution_cost: float
    nodes: list[int]
    flows: pd.DataFrame  # origin, destination, flow
    distances: pd.DataFrame  # start, end, distance


@dataclass(frozen=True)
class Network:
    points: np.ndarray  # x and y of each node
    flows: np.ndarray  # from each node (row) to each other node (column)
    costs: tuple[float, float, float]  # collection, transfer, distribution


def load(name: str) -> Data:
    """Load a problem by name, such as phub3-20-4."""
    file, *numbers = name.split("-")
    if len(numbers) != 2 or not all(number.isdigit() for number in numbers):
        raise ValueError(f"Use a name such as {file}-20-4, for 20 nodes and 4 hubs")
    n, p = map(int, numbers)
    network = read_network(instances.locate(HERE, file), "APdata200")
    if n % ROWS or not 0 < n <= len(network.points):
        raise ValueError(f"The number of nodes must be a multiple of {ROWS} up to 200")
    if not 0 < p < n:
        raise ValueError(f"The number of hubs must be between 1 and {n - 1}")
    network = combine_nodes(network, n)

    nodes = list(range(1, n + 1))
    x, y = network.points.T
    # The published results use distances divided by 1000.
    distances = np.hypot(x[:, None] - x, y[:, None] - y) / 1000
    pairs = {"first": np.repeat(nodes, n), "second": np.tile(nodes, n)}
    return Data(
        p,
        *network.costs,
        nodes,
        pd.DataFrame({**pairs, "flow": network.flows.ravel()}).rename(
            columns={"first": "origin", "second": "destination"}
        ),
        pd.DataFrame({**pairs, "distance": distances.ravel()}).rename(
            columns={"first": "start", "second": "end"}
        ),
    )


def read_network(path: Path, part: str) -> Network:
    """Read a network. The file has several parts, each with a title and two rulers."""
    ruler = "*" * 38
    text = path.read_text().split(f"FILE {part}\n", 1)[1]
    words = text.split(ruler)[1].split()
    n = int(words[0])
    numbers = np.array(words[1:], dtype=float)
    if len(numbers) != 2 * n + n * n + 4:
        raise ValueError(f"{part} in {path.name} doesn't match its header")
    collection, transfer, distribution = numbers[-3:].tolist()
    return Network(
        points=numbers[: 2 * n].reshape(n, 2),
        flows=numbers[2 * n : -4].reshape(n, n),
        costs=(collection, transfer, distribution),
    )


def combine_nodes(network: Network, n: int) -> Network:
    """Make a network with n nodes, by dividing the area into n boxes.

    There are five rows of boxes, and each box has the same number of nodes. They are
    combined into one node.
    """
    x, y = network.points.T
    box = np.empty(len(x), dtype=int)
    by_y = np.lexsort((x, y))  # sorted by y, and by x if y is the same
    for row, in_row in enumerate(np.array_split(by_y, ROWS)):
        by_x = in_row[np.lexsort((y[in_row], x[in_row]))]
        for column, in_box in enumerate(np.array_split(by_x, n // ROWS)):
            box[in_box] = row * (n // ROWS) + column

    is_in_box = (box == np.arange(n)[:, None]).astype(float)  # new node, old node
    flows = is_in_box @ network.flows @ is_in_box.T
    # Nodes with more flow count more for the place of the new node.
    weights = is_in_box * (network.flows.sum(axis=0) + network.flows.sum(axis=1))
    points = weights @ network.points / weights.sum(axis=1, keepdims=True)
    return Network(points, flows, network.costs)


if __name__ == "__main__":
    # Read every file once, and make the problems that have published results.
    for file in instances.names(HERE):
        for n in (10, 20, 25, 40, 50):
            data = load(f"{file}-{n}-2")
            print(f"{file}-{n}", len(data.nodes), data.flows["flow"].sum())
