"""Data of the network design problem: nodes, links with capacity modules, demands."""

import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common.instances import locate

HERE = Path(__file__).parent


@dataclass
class Data:
    nodes: list[str]
    links: pd.DataFrame  # columns from, to and routing, the cost for each unit of flow
    modules: pd.DataFrame  # columns link, module, capacity and cost
    demands: pd.DataFrame  # columns from, to and value
    only_one: bool  # whether a link can have only one module


def load(name: str = "pdh-UUM") -> Data:
    """Read a network. The last letter says how links get their capacity.

    With ``M``, a link can have several modules of each kind. With ``E``, it can have at
    most one module.
    """
    network, _, variant = name.rpartition("-")
    if variant not in ("UUM", "UUE"):
        raise ValueError(f"Unknown variant {variant}")
    lines = locate(HERE, network).read_text().splitlines()
    section, nodes, links, modules, demands = "", [], [], [], []
    for line in lines:
        words = re.findall(r"[^\s()]+", line.partition("#")[0])
        if not words:
            continue
        if line[0] not in " \t":
            section = words[0]
        elif section == "NODES":
            nodes.append(words[0])
        elif section == "LINKS":
            # The link has its nodes, capacity and cost that exist already, the cost for
            # each unit of flow, a fixed cost, and the capacity and cost of each module.
            link, start, end, exists, exists_cost, routing, _, *sizes = words
            if float(exists) or float(exists_cost):
                raise ValueError(f"Link {link} has capacity at the start")
            links.append((link, start, end, float(routing)))
            pairs = zip(sizes[::2], sizes[1::2], strict=True)
            modules += [
                (link, f"m{number}", float(capacity), float(cost))
                for number, (capacity, cost) in enumerate(pairs, start=1)
            ]
        elif section == "DEMANDS":
            demands.append((words[1], words[2], float(words[4])))
    return Data(
        nodes,
        pd.DataFrame(links, columns=["link", "from", "to", "routing"]),
        pd.DataFrame(modules, columns=["link", "module", "capacity", "cost"]),
        pd.DataFrame(demands, columns=["from", "to", "value"]),
        only_one=variant == "UUE",
    )
