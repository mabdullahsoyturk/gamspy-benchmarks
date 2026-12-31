"""Read OR-Library data envelopment analysis problems into DataFrames."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent
DEPARTMENTS = [
    "general expenditure",
    "equipment expenditure",
    "research income",
    "undergraduates",
    "taught postgraduates",
    "research postgraduates",
    # The other four columns are the rating of the research, which isn't used here.
    *("outstanding", "above average", "average", "below average"),
]
COUNCILS = [
    "total cost",
    "non-council properties",
    "rebates",
    "summonses",
    "net present value of collected rates",
]
COLUMNS = {"dea1": DEPARTMENTS, "dea2": DEPARTMENTS, "dea4": COUNCILS}


@dataclass(frozen=True)
class Data:
    inputs: pd.DataFrame  # unit, measure, amount
    outputs: pd.DataFrame  # unit, measure, amount


def load(name: str) -> Data:
    """Load a problem by name: dea4, or dea2-in and dea2-out for university departments.

    The end of the name says if the research income is an input or an output.
    """
    file, _, income = name.partition("-")
    text = instances.locate(HERE, file).read_text()
    if file == "dea4":
        return parse(text, COUNCILS, COUNCILS[:1], COUNCILS[1:])
    inputs, students = DEPARTMENTS[:2], DEPARTMENTS[3:6]
    if income == "in":
        return parse(text, DEPARTMENTS, [*inputs, "research income"], students)
    if income == "out":
        return parse(text, DEPARTMENTS, inputs, [*students, "research income"])
    raise ValueError(f"Unknown problem {name}. Use {file}-in or {file}-out.")


def parse(text: str, columns: list[str], inputs: list[str], outputs: list[str]) -> Data:
    rows = [line.split() for line in text.splitlines() if line.strip()]
    table = pd.DataFrame(rows, columns=columns, dtype=float)
    table.insert(0, "unit", range(1, len(table) + 1))
    amounts = table.melt(id_vars="unit", var_name="measure", value_name="amount")
    return Data(
        amounts[amounts["measure"].isin(inputs)],
        amounts[amounts["measure"].isin(outputs)],
    )


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for name in ("dea1-in", "dea1-out", "dea2-in", "dea2-out", "dea4"):
        data = load(name)
        print(name, data.inputs["unit"].nunique())
        print(pd.concat([data.inputs, data.outputs]).groupby("measure")["amount"].sum())
