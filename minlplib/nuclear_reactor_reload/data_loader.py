"""Data of the nuclear reactor reload problem.

The numbers are from the files `c-reload-14a.dat` and `c-reload-q-25.dat` of the
MacMINLP collection. The CSV files hold the matrix G: how much the neutrons made in
node `from` add to the flux in node `node`.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"


@dataclass(frozen=True)
class Data:
    name: str
    coupling: pd.DataFrame  # columns node, from, share (the matrix G)
    nodes: int
    ages: int  # a bundle stays for this many cycles
    trajectories: int  # bundles of each age
    steps: int  # points in time in the cycle, the first and the last included
    halves: list[tuple[int, int]]  # pairs of half nodes that hold one bundle
    fresh: float = 1.2  # multiplication factor of a fresh bundle (kfresh)
    power: float = 364  # conspw, called Pc in the paper
    burnup: float = 6e-6  # loss of the factor per unit of energy (alpha)
    peak: float = 2  # most power density of a node, compared with the mean (flim)
    cycle: float = 350  # length of the cycle (cytime)

    @property
    def size(self) -> dict[int, float]:
        """Volume of each node: a half node on the diagonal counts 0.5."""
        half = {node for pair in self.halves for node in pair}
        return {node: 0.5 if node in half else 1.0 for node in range(1, self.nodes + 1)}


INSTANCES = {
    # A core with 14 nodes, of which 4 are halves on the diagonal
    "c-reload-14a": dict(
        nodes=14, ages=4, trajectories=3, steps=6, halves=[(1, 7), (11, 14)]
    ),
    # A quarter of a randomly generated core with 25 nodes
    "c-reload-q-25": dict(nodes=25, ages=5, trajectories=5, steps=8, halves=[]),
}


def load(name: str = "c-reload-14a") -> Data:
    coupling = pd.read_csv(DATA / f"{name}.csv")
    return Data(name=name, coupling=coupling, **INSTANCES[name])
