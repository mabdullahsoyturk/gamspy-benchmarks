"""Data of the spanning tree problem: the edges with their costs and the diameter."""

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common.instances import locate

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    diameter: int  # most edges between two vertices of the tree
    edges: pd.DataFrame  # columns one, two, cost


def load(name: str = "s_v20_a50_d5") -> Data:
    content = json.loads(locate(HERE, name).read_text())
    # The depths in the model are numbers, so the vertices need other names. Otherwise,
    # GAMS would put the depths in the order of the vertices.
    edges = [(f"v{one}", f"v{two}") for one, two in content["en"]]
    return Data(
        diameter=content["diameter"],
        edges=pd.DataFrame(edges, columns=["one", "two"]).assign(cost=content["ws"]),
    )
