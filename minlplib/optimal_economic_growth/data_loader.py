"""Data of the optimal economic growth problem.

The numbers are from the models `ramsey` and `chakra` in the GAMS Model Library, which
define their instances by formulas. The formulas are repeated here.
"""

import math
from dataclasses import dataclass

import pandas as pd

INSTANCES = ("ramsey", "chakra")


@dataclass(frozen=True)
class Data:
    years: list[str]  # the last one is only there for the capital at the end
    productivity: pd.Series  # output of one unit of capital in each year
    capital_exponent: float  # exponent of capital in the production function
    depreciation: float  # part of the capital that is lost in a year
    first_capital: float
    # What must be left at the end
    last_capital: float  # least capital
    last_growth: float  # least capital compared with the year before
    # Limits of each year
    least_consumption: float
    least_investment: float
    most_investment: pd.Series
    # Utility
    weight: pd.Series  # weight of the utility of each year
    utility_exponent: float  # exponent of consumption, or 0 for the logarithm


def load(name: str) -> Data:
    """Load the instance "ramsey" or "chakra"."""
    if name == "ramsey":
        return ramsey()
    if name == "chakra":
        return chakra()
    raise ValueError(f"Unknown instance {name}. Choose one of {', '.join(INSTANCES)}.")


def ramsey() -> Data:
    years = [str(year) for year in range(1990, 2002)]
    first_capital, consumption, investment = 3, 0.95, 0.05
    exponent, labor_growth, discount = 0.25, 0.03, 0.95
    productivity = (consumption + investment) / first_capital**exponent

    # The last year stands for all later years, too.
    weight = [discount**n for n in range(1, 12)]
    weight[-1] /= 1 - discount
    return Data(
        years=years,
        productivity=pd.Series(
            [
                productivity * (1 + labor_growth) ** ((1 - exponent) * n)
                for n in range(11)
            ],
            index=years[:-1],
        ),
        capital_exponent=exponent,
        depreciation=0,
        first_capital=first_capital,
        last_capital=0,
        last_growth=1 + labor_growth,
        least_consumption=consumption,
        least_investment=investment,
        most_investment=pd.Series(
            [investment * 1.15**n for n in range(11)], index=years[:-1]
        ),
        weight=pd.Series(weight, index=years[:-1]),
        utility_exponent=0,
    )


def chakra() -> Data:
    years = [str(year) for year in range(21)]
    first_capital, first_output = 15, 4.275
    exponent, labor_growth, progress = 0.75, 0.025, 0.01
    elasticity, discount = 0.9, 0.03

    def productivity(n: int) -> float:
        growth = labor_growth * (1 - exponent) + progress
        return first_output / first_capital**exponent * (1 + growth) ** n

    # At the end, the output must have grown by 6% per year.
    last_output = first_output * 1.06**20
    return Data(
        years=years,
        productivity=pd.Series([productivity(n) for n in range(20)], index=years[:-1]),
        capital_exponent=exponent,
        depreciation=0.05,
        first_capital=first_capital,
        last_capital=(last_output / productivity(20)) ** (1 / exponent),
        last_growth=0,
        least_consumption=1,
        least_investment=-math.inf,
        most_investment=pd.Series(math.inf, index=years[:-1]),
        weight=pd.Series([(1 + discount) ** -n for n in range(20)], index=years[:-1]),
        utility_exponent=1 - elasticity,
    )
