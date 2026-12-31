"""Read OR-Library portfolio rebalancing problems into DataFrames."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances
from or_library.single_period_portfolio_optimization.data_loader import (
    parse as parse_returns,
)

HERE = Path(__file__).parent
COLUMNS = [
    "price",
    "held",
    "fixed_buy",
    "fixed_sell",
    "unit_buy",
    "unit_sell",
    "least_buy",
    "least_sell",
    "most_buy",
    "most_sell",
]


@dataclass(frozen=True)
class Data:
    assets: pd.DataFrame  # asset, mean return, deviation, and the columns above
    correlations: pd.DataFrame  # first, second, correlation: in both orders
    count: int  # the new portfolio can have at most this many assets
    budget: float  # limit for the cost of all trades
    cash: float  # new money for the portfolio, or money to take out if negative
    target: float  # mean return that the new portfolio must have


def load(name: str) -> Data:
    """Load a problem by file and target, such as portreb1-0.005.

    Without a target, the new portfolio needs the mean return of the current one.
    """
    file, _, target = name.partition("-")
    return parse(instances.locate(HERE, file).read_text(), float(target or "nan"))


def parse(text: str, target: float = float("nan")) -> Data:
    size, count, budget, cash, *words = text.split()
    end = 10 * int(size)
    trades = pd.DataFrame(
        [[float(word) for word in words[k : k + 10]] for k in range(0, end, 10)],
        columns=COLUMNS,
    )
    # The rest has the same format as the single-period problems.
    returns, correlations = parse_returns(" ".join([size, *words[end:]]))
    assets = pd.concat([returns, trades], axis=1)
    if pd.isna(target):
        worth = assets["price"] * assets["held"]
        target = float((assets["mean"] * worth).sum() / worth.sum())
    return Data(assets, correlations, int(count), float(budget), float(cash), target)


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, len(data.assets), data.count, data.budget, data.cash, data.target)
