"""Data of the contract selection problem.

The numbers are from the files `MotivatingExampleModelv1.gms` and
`LargeExampleModelv1.gms` of B. A. Calfa and I. E. Grossmann on minlp.org.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"
# Folder with the numbers, and curve that says how the price depends on the sales
CASES = {
    "procurement2mot": ("small", "elasticity"),
    "procurement1mot": ("small", "logit"),
    "procurement1large": ("large", "logit"),
}


@dataclass(frozen=True)
class Data:
    curve: str  # "elasticity" or "logit"
    products: pd.DataFrame  # numbers of the two price curves
    recipes: pd.DataFrame  # process, chemical, amount: made if negative, else used
    capacity: pd.Series  # of each process in a period
    operating_cost: pd.DataFrame  # of each process (row) in each period (column)
    supply: pd.DataFrame  # most of each material (row) in each period (column)
    spot_price: pd.DataFrame  # by material and period (rows) and scenario (columns)
    price_error: pd.DataFrame  # of the selling price, by product and scenario
    contract_price: pd.Series  # factor for each material
    contract_amount: pd.Series  # factor for each material
    stock_limit: pd.Series  # of each chemical that can be stored
    stock_cost: float = 0.03
    least_sales: float = 0.1  # of each product in each period


def load(name: str = "procurement2mot") -> Data:
    if name not in CASES:
        raise ValueError(f"Unknown instance: {name}")
    size, curve = CASES[name]
    folder = DATA / size
    text = {"process": str, "chemical": str, "material": str, "product": str}
    processes = pd.read_csv(folder / "processes.csv", dtype=text).set_index("process")
    recipes = pd.read_csv(folder / "recipes.csv", dtype=text)
    supply = pd.read_csv(folder / "supply.csv", dtype=text).set_index("material")
    if size == "small":
        price = pd.Series({"A": 1.7})
        amount = pd.Series({"A": 1.0})
        stock_limit = pd.Series({"D": 6.0})
    else:
        # The source halves the numbers of the last material.
        price = pd.Series(1.0, supply.index)
        price["10"] = 0.5
        amount = price
        stock_limit = pd.Series(100.0, [str(number) for number in range(1, 29)])
    return Data(
        curve=curve,
        products=pd.read_csv(folder / "products.csv", dtype=text).set_index("product"),
        recipes=recipes,
        capacity=processes["capacity"],
        operating_cost=processes.drop(columns="capacity"),
        supply=supply,
        spot_price=pd.read_csv(folder / "spot_prices.csv", dtype=text).set_index(
            ["material", "period"]
        ),
        price_error=pd.read_csv(folder / "price_errors.csv", dtype=text).set_index(
            "product"
        ),
        contract_price=price,
        contract_amount=amount,
        stock_limit=stock_limit,
    )
