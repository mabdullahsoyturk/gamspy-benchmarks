"""Data of the gas network validation problem.

GasLib has XML files. The network file (.net) has the nodes, pipes and compressor
stations, and the scenario file (.scn) has the flow at each entry and exit. The limits
of the compressors are in ``compressors.csv``.
"""

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
VERSION = "v1-20211130"
GAS = "{http://gaslib.zib.de/Gas}"


@dataclass(frozen=True)
class Data:
    # Columns supply (1000 m³ per hour, negative for an exit), low and high (pressure)
    nodes: pd.DataFrame
    # Columns start, end, length (m), diameter (m) and roughness (m)
    pipes: pd.DataFrame
    # Columns start, end, low (pressure at the start) and high (pressure at the end)
    stations: pd.DataFrame
    # Limits of the compressors, which are the same in all stations of a network
    compressor: pd.Series
    max_flow: float  # in each pipe and station


def load(name: str = "GasLib-40") -> Data:
    network = ET.parse(HERE / "data" / f"{name}-{VERSION}.net").getroot()
    scenario = ET.parse(HERE / "data" / f"{name}-{VERSION}.scn").getroot()
    supply = {
        node.get("id"): _value(node, "flow")
        * (1 if node.get("type") == "entry" else -1)
        for node in scenario.iter(f"{GAS}node")
    }
    nodes = [
        (
            node.get("id"),
            supply.get(node.get("id"), 0),
            _value(node, "pressureMin"),
            _value(node, "pressureMax"),
        )
        for kind in ("source", "sink", "innode")
        for node in network.iter(GAS + kind)
    ]
    pipes = [
        (
            pipe.get("id"),
            pipe.get("from"),
            pipe.get("to"),
            _value(pipe, "length") * 1000,
            _value(pipe, "diameter") / 1000,
            _value(pipe, "roughness") / 1000,
        )
        for pipe in network.iter(f"{GAS}pipe")
    ]
    stations = [
        (
            station.get("id"),
            station.get("from"),
            station.get("to"),
            _value(station, "pressureInMin"),
            _value(station, "pressureOutMax"),
        )
        for station in network.iter(f"{GAS}compressorStation")
    ]
    limits = pd.read_csv(HERE / "data" / "compressors.csv", index_col="network")
    return Data(
        nodes=_table(nodes, ["supply", "low", "high"]),
        pipes=_table(pipes, ["start", "end", "length", "diameter", "roughness"]),
        stations=_table(stations, ["start", "end", "low", "high"]),
        compressor=limits.loc[name],
        max_flow=max(_value(pipe, "flowMax") for pipe in network.iter(f"{GAS}pipe")),
    )


def _value(entry: ET.Element, key: str) -> float:
    return float(entry.find(GAS + key).get("value"))


def _table(rows: list[tuple], columns: list[str]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["name", *columns]).set_index("name")
