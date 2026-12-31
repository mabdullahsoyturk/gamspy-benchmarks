"""Read OR-Library index tracking problems into DataFrames."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from common import instances

HERE = Path(__file__).parent
WEEKS = 145  # the first half of the 290 weeks, as in the source
FIRST_MONEY = 1_000_000  # what the current portfolio was worth in week 0


@dataclass(frozen=True)
class Data:
    stocks: pd.DataFrame  # stock, held: share of the current portfolio
    returns: pd.DataFrame  # stock, week, logarithmic return in percent
    index: pd.DataFrame  # week, logarithmic return of the index in percent
    money: float  # value of the current portfolio in the last week
    budget: float  # limit for the cost of all trades, as a share of the money
    count: int = 10  # number of stocks in the new portfolio
    least: float = 0.01  # smallest share of a stock in the new portfolio
    unit_cost: float = 0.01  # cost of a trade as a share of its value
    fixed_cost: float = 100  # cost of a trade of any size


def load(name: str) -> Data:
    """Load a problem by file and cost limit, such as indtrack1-0.01."""
    file, _, budget = name.partition("-")
    if not budget:
        raise ValueError(f"{name} has no cost limit, such as {name}-0.01")
    prices = parse(instances.locate(HERE, file).read_text())
    return build_problem(prices[:, : WEEKS + 1], float(budget))


def parse(text: str) -> np.ndarray:
    """Return the prices, with one row for the index and one for each stock."""
    size, weeks, *words = text.split()
    prices = np.array(words, dtype=float).reshape(-1, int(weeks) + 1)
    # indtrack7 and indtrack8 have one more stock than their first line says.
    if len(prices) - 1 not in (int(size), int(size) + 1):
        raise ValueError("The file doesn't have the expected number of stocks.")
    return prices


def build_problem(prices: np.ndarray, budget: float, count: int = 10) -> Data:
    """Build the problem of the source from the prices.

    The current portfolio has the first stocks of the file. In week 0, each of them
    was worth the same.
    """
    returns = pd.DataFrame(100 * np.diff(np.log(prices)))
    returns.columns += 1
    returns = returns.melt(
        ignore_index=False, var_name="week", value_name="return"
    ).reset_index(names="stock")
    is_index = returns["stock"] == 0

    stocks = pd.DataFrame({"stock": range(1, len(prices))})
    units = FIRST_MONEY / count / prices[1:, 0] * (stocks["stock"] <= count)
    worth = units * prices[1:, -1]
    stocks["held"] = worth / worth.sum()
    return Data(
        stocks,
        returns[~is_index],
        returns.loc[is_index, ["week", "return"]],
        float(worth.sum()),
        budget,
        count,
    )


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(f"{name}-0.01")
        print(name, len(data.stocks), len(data.index), round(data.money))
