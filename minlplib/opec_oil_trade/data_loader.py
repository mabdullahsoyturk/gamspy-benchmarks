"""Data of oil trade and production of OPEC.

The numbers are from the model `otpop` in the GAMS Model Library. There is only one
instance. Prices are in dollars for a barrel, and oil and energy in millions of barrels
a day.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    years: list[int]  # years that are planned, where the first one is known
    old_prices: pd.Series  # known prices, including the first planned year
    first_sales: float  # sales of OPEC in the first year
    first_demand: float  # demand of the world for energy in the first year
    demand_growth: float  # in a year
    supply_elasticity: float  # of energy that isn't from OPEC, for the current price
    lag: int  # years from an investment in other energy to its supply
    memory: list[
        float
    ]  # weights of this year and the years before in the expected price
    lowest_price: float  # expected price from which on others invest in new energy
    highest_price: float  # expected price at which they supply all new energy
    capacity: pd.Series  # largest sales of OPEC
    cost_share: float  # part of the price for production and delivery
    first_spending: float  # billion dollars that OPEC spends in the first year
    spending_growth: float  # in a year
    interest: float  # in a year
    ground_value: float  # weight of the oil that is left in the ground
    target_growth: float  # of the price that is to be reached, in a year


def load() -> Data:
    """Load the only instance."""
    years = range(1974, 1991)
    old_prices = pd.Series(3.5, index=range(1965, 1975))
    old_prices[[1972, 1973, 1974]] = [4, 7, 10]
    capacity = {
        year: 32.25 + 3 * min(year - 1974, 6) + 0.9 * max(year - 1980, 0)
        for year in years
    }
    return Data(
        years=list(years),
        old_prices=old_prices,
        first_sales=29.4,
        first_demand=88.2,
        demand_growth=0.04,
        supply_elasticity=0.2,
        lag=4,
        memory=[0.5, 0.3, 0.2],
        lowest_price=3,
        highest_price=9,
        capacity=pd.Series(capacity),
        cost_share=0.25,
        first_spending=20,
        spending_growth=0.07,
        interest=0.03,
        ground_value=0.25,
        target_growth=0.02,
    )
