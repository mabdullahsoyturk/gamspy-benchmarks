"""Data of the household consumption problem.

The numbers are from the model `hhfair` in the GAMS Model Library. There is only one
instance.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    periods: int
    hours: float  # hours in a period
    work_max: float  # most hours of work in a period
    wage: float  # pay for an hour of work
    price: float  # price of a unit of goods
    interest: float  # interest rate for a period
    tax: float  # income tax rate
    transfer: float  # money that the state pays in a period
    first_assets: float  # assets at the start
    first_money: float  # money at the start
    last_wealth: float  # assets and money that must be left at the end
    consumption_weight: float  # weight of consumption, compared with free time
    exponent: float  # exponent of consumption and free time in the utility
    discount: float  # weight of a period compared with the one before
    money_share: float  # part of the spending that must be held as money
    money_hours: float  # hours lost if one more unit of money is held


def load() -> Data:
    """Load the only instance."""
    return Data(
        periods=3,
        hours=1004.72366,
        work_max=400,
        wage=1,
        price=1,
        interest=0.07,
        tax=0.2,
        transfer=0,
        first_assets=1000,
        first_money=100,
        last_wealth=1100,
        consumption_weight=0.5,
        exponent=0.5,
        discount=0.944,
        money_share=0.255905,
        money_hours=1,
    )
