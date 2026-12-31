"""Data of the AC optimal power flow problem.

The instances are case files of MATPOWER. Each file has the tables `bus`, `gen`,
`branch` and `gencost` as MATLAB matrices. We made up the small cases example and
example-congested, in the same format.
"""

import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from common.instances import locate

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    """Powers are in units of `base` megawatts, and voltages are relative numbers."""

    base: float
    reference: str  # bus whose voltage has the angle 0
    buses: pd.DataFrame  # demand, shunt and voltage limits
    generators: pd.DataFrame  # bus, limits and cost
    arcs: pd.DataFrame  # two for each line, one from each end
    limits: pd.Series  # largest power of a line, if there is one


def read_table(text: str, name: str) -> np.ndarray:
    body = re.search(rf"mpc\.{name} = \[(.*?)\];", text, re.DOTALL)[1]
    rows = [
        line.partition("%")[0].replace(";", " ").split() for line in body.split("\n")
    ]
    return np.array([row for row in rows if row], dtype=float)


def read_case(name: str) -> str:
    """Return the text of a case file."""
    own = name.startswith("example")
    path = HERE / "data" / f"{name}.m" if own else locate(HERE, name)
    return path.read_text()


def load(name: str = "example", simple: bool = False) -> Data:
    """Read a case. The simple version has no transformers and no shunts."""
    text = read_case(name)
    base = float(re.search(r"mpc\.baseMVA = (.*?);", text)[1])
    bus, gen, branch, cost = (
        read_table(text, table) for table in ("bus", "gen", "branch", "gencost")
    )
    # Costs are quadratic functions here, and the last column is the constant.
    assert (cost[:, 0] == 2).all() and (cost[:, 3] == 3).all()
    on = gen[:, 7] > 0
    gen, cost = gen[on], cost[: len(gen)][on]
    branch = branch[branch[:, 10] > 0]
    label = {number: f"bus-{int(number)}" for number in bus[:, 0]}

    buses = pd.DataFrame(
        bus[:, [2, 3, 4, 5]] / base,
        columns=["demand_p", "demand_q", "shunt_g", "shunt_b"],
        index=list(label.values()),
    )
    buses["least_voltage"], buses["most_voltage"] = bus[:, 12], bus[:, 11]
    if simple:
        buses[["shunt_g", "shunt_b"]] = 0.0
    generators = pd.DataFrame(
        gen[:, [9, 8, 4, 3]] / base,
        columns=["least_p", "most_p", "least_q", "most_q"],
        index=[f"generator-{number}" for number in range(1, len(gen) + 1)],
    )
    generators["bus"] = [label[number] for number in gen[:, 0]]
    generators[["square", "linear", "fixed"]] = cost[:, 4:7]
    lines = [f"line-{number}" for number in range(1, len(branch) + 1)]
    limited = branch[:, 5] > 0
    return Data(
        base=base,
        reference=label[bus[bus[:, 1] == 3][0, 0]],
        buses=buses,
        generators=generators,
        arcs=compute_arcs(branch, lines, label, simple),
        limits=pd.Series(branch[:, 5] / base, index=lines)[limited],
    )


def compute_arcs(
    branch: np.ndarray, lines: list[str], label: dict[float, str], simple: bool
) -> pd.DataFrame:
    """Return how the voltages at both ends of a line give the current at one end.

    The current at the start of an arc is own * (voltage at the start of the arc) +
    other * (voltage at its end), all as complex numbers.
    """
    start, end, resistance, reactance, charging = branch[:, :5].T
    ratio, shift = branch[:, 8], branch[:, 9]
    series = 1 / (resistance + 1j * reactance)
    whole = series + 0.5j * charging
    # A ratio of 0 in the file means that there is no transformer.
    size = np.where((ratio == 0) | simple, 1, ratio)
    tap = size * np.exp(1j * np.radians(shift) * (not simple))
    parts = [
        (start, end, whole / size**2, -series / np.conj(tap)),
        (end, start, whole, -series / tap),
    ]
    return pd.concat(
        pd.DataFrame(
            {
                "line": lines,
                "start": [label[number] for number in one],
                "end": [label[number] for number in two],
                "own_g": own.real,
                "own_b": own.imag,
                "other_g": other.real,
                "other_b": other.imag,
            }
        )
        for one, two, own, other in parts
    )
