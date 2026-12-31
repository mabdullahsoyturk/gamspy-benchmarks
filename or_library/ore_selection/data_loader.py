"""Read OR-Library ore selection problems into DataFrames."""

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent
# The files only have the grades. All other numbers come from the paper, Table 2 and
# Sections 4 and 5.
OPTIONS = pd.DataFrame(
    [
        ("waste", 1.5, 0),
        ("dump leach", 3.525, 0.45),
        ("heap leach", 5.775, 0.7),
        ("mill", 10.275, 0.95),
    ],
    columns=["option", "cost", "recovery"],  # cost in dollars per ton
)
SIZES = {"osp1": 50 * 50, "osp2": 260 * 300}
TARGETS = {"osp1": 350_000, "osp2": 4_550_000}  # payoff in dollars


@dataclass(frozen=True)
class Data:
    grades: pd.DataFrame  # simulation, block, grade: grams of gold in a ton
    target: float  # payoff in dollars that should be reached
    risk_factor: float  # weight of the risk, for a weight of 1 for the mean payoff
    options: pd.DataFrame = field(default_factory=lambda: OPTIONS)
    price: float = 9.0  # dollars for a gram of gold
    weight: float = 12.5  # tons in a block


def load(name: str) -> Data:
    """Load a problem by name, such as osp1-0.01: the file and the risk factor."""
    file, _, factor = name.partition("-")
    text = instances.locate(HERE, file).read_text()
    return parse(text, SIZES[file], TARGETS[file], float(factor))


def parse(text: str, size: int, target: float, risk_factor: float) -> Data:
    values = pd.Series(text.split()).astype(float)
    if len(values) % size:
        raise ValueError("The file doesn't have a grade for every block.")
    # All blocks of the first simulation come first, then those of the second one.
    simulation, block = values.index // size + 1, values.index % size + 1
    grades = pd.DataFrame({"simulation": simulation, "block": block, "grade": values})
    return Data(grades, target, risk_factor)


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(f"{name}-0.01")
        blocks, simulations = (
            data.grades["block"].max(),
            data.grades["simulation"].max(),
        )
        print(name, blocks, simulations, data.grades["grade"].mean())
