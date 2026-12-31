"""Data of the cash management problem.

The files have three tables: the limit of each machine, the budget of each day, and the
six numbers of the forecast for each machine and day. In the small instance they are in
one file, and in the others each table has its own file.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common.instances import locate

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    most_shortages: pd.Series  # days on which a machine can get too little cash
    budget: pd.Series
    # One row for each machine and day. The columns x, y, xy, u and constant are the
    # coefficients of the forecast. The last one is largest_shortage.
    forecast: pd.DataFrame


def load(name: str = "5_25_1") -> Data:
    if (HERE / "data" / f"atm_{name}.dat").exists():
        files = [f"atm_{name}"]
    else:
        files = [f"atm_rand{table}_{name}" for table in ("A", "D", "AD")]
    lines = [
        line.split()
        for file in files
        for line in locate(HERE, file).read_text().splitlines()
    ]

    # The first word of a row is a machine or a day. All other lines are headings.
    limits = {row[0]: int(row[1]) for row in lines if _starts(row, "ATM", 2)}
    budget = {row[0]: float(row[1]) for row in lines if _starts(row, "DATE", 2)}
    rows = [row for row in lines if _starts(row, "ATM", 8)]
    if len(rows) != len(limits) * len(budget):
        raise ValueError(f"{name} doesn't have a forecast for each machine and day")
    return Data(
        most_shortages=pd.Series(limits),
        budget=pd.Series(budget),
        forecast=pd.DataFrame(
            [[float(value) for value in row[2:]] for row in rows],
            index=pd.MultiIndex.from_tuples([(row[0], row[1]) for row in rows]),
            columns=["x", "y", "xy", "u", "constant", "largest_shortage"],
        ),
    )


def _starts(row: list[str], word: str, length: int) -> bool:
    return len(row) == length and row[0].startswith(word)
