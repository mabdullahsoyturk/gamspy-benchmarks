"""Data of the ETA-MACRO model of energy and economy in the USA.

The numbers are from the model `etamac` in the GAMS Model Library. There is only one
instance. Amounts of money are in trillions of dollars, electricity in trillions of kWh
and other energy in quadrillions of BTU.
"""

from dataclasses import dataclass

BASE_YEAR = 1985


@dataclass(frozen=True)
class Data:
    years: list[int]  # the base year and the last year of each period
    # Values of the base year
    capital: float
    electricity: float
    other_energy: float
    investment: float
    consumption: float
    electricity_price: float  # dollars for 1,000 kWh
    other_energy_price: float  # dollars for a million BTU
    reference_price: float  # price of other energy to which the production is fitted
    # Growth in a year
    labor_growth: float
    electricity_price_growth: float
    other_energy_price_growth: float
    # Production
    remaining: float  # part of the capital and the old production left after a year
    capital_share: float  # of the capital in capital and labor
    electricity_share: float  # of the electricity in the energy
    elasticity: float  # between capital with labor and energy
    # Preferences and limits
    discount: float  # weight of the next year compared with this year
    smallest_growth: float  # new capacity compared with the growth of the base year


def load() -> Data:
    """Load the only instance."""
    return Data(
        years=list(range(BASE_YEAR, 2031, 5)),
        capital=10.9,
        electricity=2.5,
        other_energy=50,
        investment=0.7,
        consumption=3.2,
        electricity_price=50,
        other_energy_price=4.5,
        reference_price=3,
        labor_growth=0.03,
        electricity_price_growth=0.01,
        other_energy_price_growth=0.02,
        remaining=0.96,
        capital_share=0.28,
        electricity_share=0.35,
        elasticity=0.45,
        discount=0.96,
        smallest_growth=0.3,
    )
