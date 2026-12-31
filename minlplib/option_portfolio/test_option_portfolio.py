import math

import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from minlplib.option_portfolio.data_loader import Data, load
from minlplib.option_portfolio.gamspy_model import build_model

PUBLISHED = Published(20762609.21, "MINLPLib, worst")


def test_option_portfolio():
    data = load()
    model = build_model(data)
    model.solve()
    assert model.status in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal)

    # The rate and the volatility of a date only matter for its contracts, so a search
    # over two numbers for each date finds the global optimum.
    lowest = _search(data, mistake=False)
    assert model.objective_value == pytest.approx(lowest, rel=1e-4)


def test_published_value():
    # The source subtracts the price of a future times its units from the price of a
    # single unit. With this mistake, the search gives the published value.
    assert PUBLISHED.matches(_search(load(), mistake=True))


def _search(data: Data, mistake: bool) -> float:
    normal = np.vectorize(lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2))))
    lowest = 0.0
    for date, row in data.dates.iterrows():
        rate, volatility = np.meshgrid(
            np.linspace(row["lowest_rate"], row["highest_rate"], 101),
            np.linspace(row["lowest_volatility"], row["highest_volatility"], 101),
        )
        future_price = row["spot_price"] * np.exp(rate * row["years"])
        spread = volatility * math.sqrt(row["years"])
        value = np.zeros_like(rate)
        contracts = data.contracts[data.contracts["date"] == date]
        for contract in contracts.itertuples():
            if contract.type == "future":
                if mistake:
                    value += future_price - contract.price * contract.units
                else:
                    value += (future_price - contract.price) * contract.units
                continue
            sign = 1 if contract.type == "call" else -1
            d1 = np.log(future_price / contract.strike) / spread + spread / 2
            value += (
                contract.units
                * np.exp(-rate * row["years"])
                * sign
                * (
                    future_price * normal(sign * d1)
                    - contract.strike * normal(sign * (d1 - spread))
                )
            )
        lowest += value.min()
    return lowest
