"""Data of the water network design problem.

There are two kinds of networks. The city network has pumps, and its numbers are from
the model `water` in the GAMS Model Library. The other networks only have pipes, and
their numbers are from the University of Bologna. Lengths, heights and diameters are in
meters, and flows in cubic meters per second.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"


@dataclass(frozen=True)
class City:
    demand: pd.Series  # of each place, 0 for a reservoir
    least_head: pd.Series  # height of a reservoir, or least height plus pressure
    reservoirs: pd.DataFrame  # places with pumps
    pipes: pd.DataFrame  # with their ends and length
    diameter: tuple[float, float]  # least and most
    friction: float  # loss of pressure for a pipe with length, flow and diameter 1
    diameter_exponent: float  # in the loss of pressure
    pipe_cost: float  # for a pipe with length and diameter 1
    cost_exponent: float  # of the diameter
    interest: float  # to compare a cost per year with a cost that is paid once


@dataclass(frozen=True)
class Network:
    nodes: pd.DataFrame  # the first one is the source
    pipes: pd.DataFrame
    diameters: pd.DataFrame  # that can be bought, with their costs


def load_city() -> City:
    nodes = pd.DataFrame(
        {
            "north-west": (6.50, 1200, 3600),
            "east": (3.25, 4000, 2200),
            "center": (3.02, 2000, 2300),
            "west": (5.16, 750, 2400),
            "south-west": (4.20, 900, 1200),
            "south": (1.50, 2000, 1000),
            "south-east": (0.00, 4000, 900),
            "north": (6.30, 3700, 3500),
        },
        index=["height", "x", "y"],
    ).T
    demand = pd.Series(
        {
            "north-west": 0,
            "east": 0,
            "center": 1.212,
            "west": 0.452,
            "south-west": 0.245,
            "south": 0.652,
            "south-east": 0.252,
            "north": 0.456,
        }
    )
    reservoirs = pd.DataFrame(
        {
            "supply": [2.5, 6.0],
            "water_cost": [0.20, 0.17],
            "pump_cost": [1.02, 1.02],
        },
        index=["north-west", "east"],
    )
    pipes = pd.DataFrame(
        [
            ("north-west", "west"),
            ("north-west", "center"),
            ("north-west", "north"),
            ("east", "north"),
            ("east", "center"),
            ("east", "south"),
            ("east", "south-east"),
            ("center", "west"),
            ("center", "south-west"),
            ("center", "south"),
            ("center", "north"),
            ("south", "south-east"),
            ("south", "south-west"),
            ("south-west", "west"),
        ],
        columns=["from", "to"],
        index=[f"pipe-{number}" for number in range(1, 15)],
    )
    places = nodes[["x", "y"]]
    steps = places.loc[pipes["from"]].to_numpy() - places.loc[pipes["to"]].to_numpy()
    pipes["length"] = (steps**2).sum(axis=1) ** 0.5
    return City(
        demand=demand,
        # A customer needs a pressure that grows with the demand.
        least_head=nodes["height"] + (7.5 + 5 * demand).where(demand > 0, 0),
        reservoirs=reservoirs,
        pipes=pipes,
        diameter=(0.15, 2.0),
        friction=1.03e-3,
        diameter_exponent=5.33,
        pipe_cost=0.069,
        cost_exponent=1.29,
        interest=0.1,
    )


def load_network(name: str) -> Network:
    """Load shamir or hanoi."""
    text = {"node": str, "pipe": str, "from": str, "to": str}
    return Network(
        nodes=pd.read_csv(DATA / f"{name}_nodes.csv", dtype=text, index_col="node"),
        pipes=pd.read_csv(DATA / f"{name}_pipes.csv", dtype=text, index_col="pipe"),
        diameters=pd.read_csv(DATA / f"{name}_diameters.csv", index_col="size"),
    )
