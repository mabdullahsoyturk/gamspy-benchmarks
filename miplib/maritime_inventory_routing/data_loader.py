"""Data of the maritime inventory routing problem.

Each instance is a folder with the same files. Most files are lists of ports, ships or
ship classes: a line has the name of a value and the value, and each entry starts with
its name. Two files have matrices with the distances and the travel times.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common.instances import locate

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    # Columns loading, fee, berths, capacity and stock (at the start)
    ports: pd.DataFrame
    # Production or use on each day. One row for each port, and one column for each day
    rate: pd.DataFrame
    # Columns capacity, cost (for each km) and discount (part of the cost without cargo)
    classes: pd.DataFrame
    # Number of ships by class, port and day on which they start
    ships: pd.Series
    distance: pd.DataFrame  # km
    travel_days: dict[str, pd.DataFrame]  # one table for each class
    lost_cost: float  # on the first day, for each unit
    lost_discount: float  # factor for each later day
    reward: float  # for each day that a ship finishes early


def load(name: str = "LR1_DR02_VC01_V6a", days: int = 120) -> Data:
    # All instances are in one archive
    folder = locate(HERE, "metadata").parent.with_name(name)
    if not folder.exists():
        raise ValueError(f"Unknown instance {name}")

    settings = _read_list(folder / "metadata.txt", first="numPeriods")[0]
    loading = _read_list(folder / "loading_port_data.txt")
    discharge = _read_list(folder / "discharge_port_data.txt")
    all_ports = loading + discharge
    ports = [port["name"][0] for port in all_ports]
    classes = _read_list(folder / "vessel_class_data.txt")
    class_names = [entry["name"][0] for entry in classes]
    ships = pd.DataFrame(
        [
            (
                class_names[int(ship["vesselClass"][0])],
                ship["initialPort"][0],
                int(ship["firstTimeAvailable"][0]),
            )
            for ship in _read_list(folder / "vessel_data.txt")
        ],
        columns=["class", "port", "day"],
    )
    rates = [entry.get("production") or entry["consumption"] for entry in all_ports]

    travel_text = (folder / "travelTimes.txt").read_text()
    return Data(
        ports=pd.DataFrame(
            {
                "loading": [port in loading for port in all_ports],
                "fee": _column(all_ports, "fixedPortFee"),
                "berths": _column(all_ports, "numBerths"),
                "capacity": _column(all_ports, "capacity"),
                "stock": _column(all_ports, "initialInventory"),
            },
            index=ports,
        ),
        rate=pd.DataFrame(
            [[float(value) for value in rate[:days]] for rate in rates],
            index=ports,
            columns=range(days),
        ),
        classes=pd.DataFrame(
            {
                "capacity": _column(classes, "capacity"),
                "cost": _column(classes, "travelCostAsTermPerKm"),
                "discount": _column(classes, "discountTravelingEmpty"),
            },
            index=class_names,
        ),
        ships=ships.value_counts(),
        distance=_matrix((folder / "distances.txt").read_text(), ports),
        travel_days={
            name: _matrix(travel_text.partition(name)[2], ports) for name in class_names
        },
        lost_cost=float(settings["spotMarketPricePerUnit"][0]),
        lost_discount=float(settings["spotMarketDiscountFactor"][0]),
        reward=float(settings["perPeriodRewardForFinishingEarly"][0]),
    )


def _read_list(path: Path, first: str = "name") -> list[dict[str, list[str]]]:
    """Return the entries of a file. Each one starts with the word ``first``."""
    entries: list[dict[str, list[str]]] = []
    for line in path.read_text().splitlines():
        if words := line.split():
            if words[0] == first:
                entries.append({})
            entries[-1][words[0]] = words[1:]
    return entries


def _column(entries: list[dict[str, list[str]]], key: str) -> list[float]:
    return [float(entry[key][0]) for entry in entries]


def _matrix(text: str, ports: list[str]) -> pd.DataFrame:
    """Read the first matrix of a text. Its rows start with the number of the port."""
    rows = [line.split() for line in text.splitlines()]
    rows = [row[1:] for row in rows if len(row) == len(ports) + 1][: len(ports)]
    values = [[float(value) for value in row] for row in rows]
    return pd.DataFrame(values, index=ports, columns=ports)
