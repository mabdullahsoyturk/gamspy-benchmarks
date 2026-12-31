"""Data of the multiperiod blending problem.

The tables in the files have a tuple as the key, which is written as a string.
"""

import json
from ast import literal_eval
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common.instances import locate


@dataclass(frozen=True)
class Data:
    periods: list[str]
    capacity: pd.Series  # of a blending tank
    supply: pd.DataFrame  # one row for each supply and period
    quality: pd.DataFrame  # of a supply, one column for each property
    price: pd.Series  # of a unit from a supply
    revenue: pd.Series  # for a unit of a product
    limits: pd.DataFrame  # least and most for each product and property
    sales: pd.DataFrame  # least and most for each product and period
    pipes: pd.DataFrame  # flow limits and costs for each pair of tanks


def read_table(table: dict, names: list[str], columns: list[str]) -> pd.DataFrame:
    """Turn a table with tuples as keys into rows."""
    rows = [
        (*literal_eval(key), *(value if isinstance(value, list) else [value]))
        for key, value in table.items()
    ]
    return pd.DataFrame(rows, columns=[*names, *columns])


def load(name: str = "mpbp_06") -> Data:
    # MINLPLib writes the numbers with two digits, but the files don't.
    number = int(name.removeprefix("mpbp_"))
    source = json.loads(locate(Path(__file__).parent, f"mpbp_{number}").read_text())
    # The model needs tanks that are empty at the start, and supplies and products
    # that can't wait.
    assert not any(source["I0"].values())
    assert not any(source["I_bounds"][tank][1] for tank in source["S"] + source["D"])
    ends = ["start", "end"]
    pipes = read_table(source["F_bounds"], ends, ["least", "most"])
    # The quality limits of the model are only for flows from tanks to products.
    assert not (pipes["start"].isin(source["S"]) & pipes["end"].isin(source["D"])).any()
    for column, table in (("fixed_cost", "alphaN"), ("unit_cost", "betaN")):
        pipes = pipes.merge(read_table(source[table], ends, [column]), on=ends)
    supply = read_table(source["FIN"], ["supply", "period"], ["amount"])
    sales = read_table(source["FD_bounds"], ["product", "period"], ["least", "most"])
    for table in (supply, sales):
        table["period"] = [f"period-{period}" for period in table["period"]]
    quality = read_table(source["CIN"], ["property", "supply"], ["value"])
    return Data(
        periods=[f"period-{period}" for period in source["T"]],
        capacity=pd.Series({tank: source["I_bounds"][tank][1] for tank in source["B"]}),
        supply=supply,
        quality=quality[["supply", "property", "value"]],
        price=pd.Series(source["betaT_s"]),
        revenue=pd.Series(source["betaT_d"]),
        limits=read_table(
            source["CD_bounds"], ["property", "product"], ["least", "most"]
        ),
        sales=sales,
        pipes=pipes,
    )
