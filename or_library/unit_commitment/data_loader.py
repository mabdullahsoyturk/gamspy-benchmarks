"""Read ramp-constrained unit commitment problems into DataFrames."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent
THERMAL_COLUMNS = [
    "unit",
    "quadratic",
    "linear",
    "constant",
    "min_power",
    "max_power",
    "status",
    "min_up",
    "min_down",
    "cold_cost",
    "hot_cost",
    "tau",
    "tau_max",
    "start_cost",
    "unused",
    "power",
    "ramp_up",
    "ramp_down",
]
HYDRO_COLUMNS = [
    "unit",
    "efficiency",
    "unused",
    "max_flow",
    "max_spill",
    "volume",
    "min_volume",
    "max_volume",
]


@dataclass(frozen=True)
class Data:
    demand: pd.DataFrame  # hour, demand
    thermal: pd.DataFrame  # unit, and the columns that the model uses
    hydro: pd.DataFrame  # unit, and the columns that the model uses
    inflow: pd.DataFrame  # unit, hour, inflow


def load(name: str) -> Data:
    """Load a problem by name, such as 10_0_1_w."""
    return parse(instances.locate(HERE, name).read_text())


def parse(text: str) -> Data:
    lines = [line.split() for line in text.splitlines() if line.strip()]
    start = {line[0]: k for k, line in enumerate(lines) if not is_number(line[0])}

    def get_header(key: str) -> int:
        return int(lines[start[key]][1])

    def get_rows(first: str, last: str) -> list[list[str]]:
        return lines[start[first] + 1 : start[last]]

    hours = range(1, get_header("HorizonLen") + 1)
    demand = [float(value) for value in lines[start["Loads"] + 1]]
    reserve = [float(value) for value in lines[start["SpinningReserve"] + 1]]

    # A unit has two lines. The second one starts with the word RampConstraints.
    rows = get_rows("ThermalSection", "HydroSection")
    thermal = pd.DataFrame(
        [map(float, a + b[1:]) for a, b in zip(rows[::2], rows[1::2], strict=True)],
        columns=THERMAL_COLUMNS,
    ).astype({"unit": int, "status": int, "min_up": int, "min_down": int})

    rows = get_rows("HydroSection", "HydroCascadeSection")
    hydro = pd.DataFrame(
        [map(float, line) for line in rows[::2]], columns=HYDRO_COLUMNS
    ).astype({"unit": int})
    inflow = pd.DataFrame(
        [
            (int(line[0]), hour, float(value))
            for line, values in zip(rows[::2], rows[1::2], strict=True)
            for hour, value in zip(hours, values, strict=True)
        ],
        columns=["unit", "hour", "inflow"],
    )

    if (len(thermal), len(hydro)) != (get_header("NumThermal"), get_header("NumHydro")):
        raise ValueError("The file doesn't have the expected number of units.")
    if any(reserve) or get_header("NumCascade") > 0:
        raise ValueError("The model has no spinning reserve and no hydro cascades.")
    if thermal[["cold_cost", "hot_cost"]].to_numpy().any():
        raise ValueError("The model has no start-up costs that depend on time.")
    return Data(
        pd.DataFrame(zip(hours, demand, strict=True), columns=["hour", "demand"]),
        thermal.drop(columns=["cold_cost", "hot_cost", "tau", "tau_max", "unused"]),
        hydro.drop(columns="unused"),
        inflow,
    )


def is_number(word: str) -> bool:
    return word[0].isdigit() or word[0] == "-"


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, len(data.thermal), len(data.hydro), data.demand["demand"].max())
