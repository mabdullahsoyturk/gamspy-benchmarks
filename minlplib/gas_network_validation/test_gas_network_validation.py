import dataclasses
import math

import gamspy as gp
import numpy as np
import pandas as pd
import pytest

from minlplib.gas_network_validation.data_loader import Data, load
from minlplib.gas_network_validation.gamspy_model import build_model

SOLVED = (
    gp.ModelStatus.OptimalGlobal,
    gp.ModelStatus.OptimalLocal,
    gp.ModelStatus.Integer,
)
NOT_SOLVED = (
    gp.ModelStatus.InfeasibleGlobal,
    gp.ModelStatus.InfeasibleLocal,
    gp.ModelStatus.IntegerInfeasible,
    gp.ModelStatus.InfeasibleNoSolution,
)

# A compressor station at the entry, and then one pipe to the exit
LIMITS = {
    "min_ratio": 1.1,
    "max_ratio": 1.5,
    "min_flow_rate": 2,
    "max_flow_rate": 15,
    "max_flow": 700,
    "min_power": 100,
    "max_power": 5000,
    "compressibility": 0.9,
    "surge_after": 0,
    "surge_before": 0,
}

# The surge line of GasLib-135: published coefficients, divided by the one of the flow
SURGE = {
    "surge_after": 83.9807904192 / 68.4204627317,
    "surge_before": 52.1899477327 / 68.4204627317,
}


def line(supply: float, first: float = 40, last: float = 45, **limits: float) -> Data:
    """Return a network with a station at the entry, and a pipe to the exit."""
    return Data(
        nodes=pd.DataFrame(
            {
                "supply": [supply, 0, -supply],
                "low": [first, 1, last],
                "high": [first, 81, 81],
            },
            index=["entry", "middle", "exit"],
        ),
        pipes=pd.DataFrame(
            {
                "start": ["middle"],
                "end": ["exit"],
                "length": [50000.0],
                "diameter": [0.8],
                "roughness": [5e-5],
            },
            index=["pipe"],
        ),
        stations=pd.DataFrame(
            {"start": ["entry"], "end": ["middle"], "low": [31.0], "high": [71.0]},
            index=["station"],
        ),
        compressor=pd.Series(LIMITS | limits),
        max_flow=10000,
    )


def factor(pressure: float) -> float:
    return 1 - 0.00290105486089 * pressure + 8.55090012351e-06 * pressure**2


def lost(pipe: pd.Series, flow: float) -> float:
    """Return the loss of squared pressure (bar²), as in the published model."""
    friction = (2 * math.log10(pipe["diameter"] / pipe["roughness"]) + 1.138) ** -2
    size = 16 * 1.01325 * 273.15 * pipe["length"]
    size /= math.pi**2 * 272.31 * pipe["diameter"] ** 5 * 0.8283804505392728
    mass = 0.8283804505392728 / 3.6 * flow
    return size * friction * factor(41.01325) * abs(mass) * mass / 1e5


def speed(pipe: pd.Series, flow: float, pressure: float) -> float:
    """Return the speed in m/s. The published factor for 1 m is 0.359469."""
    return 0.359469 / pipe["diameter"] ** 2 * abs(flow) * factor(pressure) / pressure


def power(data: Data, flow: float, before: float, after: float) -> float:
    part = 154.0413851351351 * data.compressor["compressibility"]
    return part * ((after / before) ** 0.2283950617283951 - 1) * flow


def check_plan(data: Data, m: gp.Container) -> None:
    """Check all rules with the raw data, and without the equations of the model."""
    pressure, flow = m["pressure"].toDict(), m["flow"].toDict()
    on, bypass = m["on"].toDict(), m["bypass"].toDict()
    raised, passed = m["raised"].toDict(), m["passed"].toDict()
    left = data.nodes["supply"].to_dict()
    for name, node in data.nodes.iterrows():
        assert node["low"] - 1e-6 <= pressure[name] <= node["high"] + 1e-6

    for name, pipe in data.pipes.iterrows():
        start, end = pressure[pipe["start"]], pressure[pipe["end"]]
        left[pipe["start"]] -= flow[name]
        left[pipe["end"]] += flow[name]
        change = start**2 - end**2
        assert change == pytest.approx(lost(pipe, flow[name]), rel=1e-4, abs=1e-3)
        assert speed(pipe, flow[name], min(start, end)) <= 50.001

    limits = data.compressor
    for name, station in data.stations.iterrows():
        before, after = pressure[station["start"]], pressure[station["end"]]
        moved = raised[name] + passed[name]
        left[station["start"]] -= moved
        left[station["end"]] += moved
        if on[name] > 0.5:
            assert bypass[name] < 0.5
            assert passed[name] == pytest.approx(0, abs=1e-4)
            assert before >= station["low"] - 1e-6
            assert after <= station["high"] + 1e-6
            ratio, rate = after / before, moved / before
            assert limits["min_ratio"] - 1e-6 <= ratio <= limits["max_ratio"] + 1e-6
            assert rate >= limits["min_flow_rate"] - 1e-6
            assert rate <= limits["max_flow_rate"] + 1e-6
            surge = limits["surge_after"] * after - limits["surge_before"] * before
            assert moved >= surge - 1e-6
            assert moved <= limits["max_flow"] + 1e-6
            used = power(data, moved, before, after)
            assert limits["min_power"] - 0.1 <= used <= limits["max_power"] + 0.1
        elif bypass[name] > 0.5:
            assert raised[name] == pytest.approx(0, abs=1e-4)
            assert before == pytest.approx(after)
        else:
            assert moved == pytest.approx(0, abs=1e-4)
    assert all(abs(value) < 1e-4 for value in left.values())


def can_carry(data: Data) -> bool:
    """Try many pressures after the station, without a solver."""
    supply = data.nodes.loc["entry", "supply"]
    before = data.nodes.loc["entry", "low"]
    pipe, limits = data.pipes.loc["pipe"], data.compressor
    after = np.append(np.linspace(1, 81, 80001), before)
    end = np.sqrt(np.maximum(after**2 - lost(pipe, supply), 0))
    good = (end >= data.nodes.loc["exit", "low"]) & (end <= 81)
    good &= speed(pipe, supply, np.maximum(end, 1)) <= 50
    ratio, used = after / before, power(data, supply, before, after)
    runs = (ratio >= limits["min_ratio"]) & (ratio <= limits["max_ratio"])
    runs &= (used >= limits["min_power"]) & (used <= limits["max_power"])
    runs &= (after <= 71) & (before >= 31) & (supply <= limits["max_flow"])
    runs &= supply >= limits["min_flow_rate"] * before
    runs &= supply <= limits["max_flow_rate"] * before
    runs &= supply >= limits["surge_after"] * after - limits["surge_before"] * before
    return bool((good & (runs | (after == before))).any())


def is_valid(data: Data) -> bool:
    model = build_model(data)
    model.solve(solver="SBB")
    if model.status in SOLVED:
        check_plan(data, model.container)
        return True
    assert model.status in NOT_SOLVED
    return False


@pytest.mark.parametrize(
    ("limits", "supply", "valid"),
    [
        ({}, 600, True),
        ({}, 605, False),
        ({"max_ratio": 1.2}, 420, True),
        ({"max_ratio": 1.2}, 425, False),
        ({"max_power": 1000}, 225, True),
        ({"max_power": 1000}, 230, False),
        ({"min_power": 2000, "max_ratio": 1.2}, 340, True),
        ({"min_power": 2000, "max_ratio": 1.2}, 335, False),
        ({"max_flow": 300}, 300, True),
        ({"max_flow": 300}, 305, False),
        ({"min_flow_rate": 6}, 240, True),
        ({"min_flow_rate": 6}, 235, False),
        ({"first": 60, "last": 65, "min_ratio": 1.15}, 300, True),
        ({"first": 60, "last": 65, "min_ratio": 1.2}, 300, False),
        ({"first": 31.5, "last": 32}, 300, True),
        ({"first": 30.5, "last": 31}, 300, False),
        ({"first": 40, "last": 1}, 970, True),
        ({"first": 40, "last": 1}, 975, False),
        ({"min_flow_rate": 0}, 25, True),
        ({"min_flow_rate": 0, **SURGE}, 26, True),
        ({"min_flow_rate": 0, **SURGE}, 25, False),
    ],
)
def test_limits(limits: dict[str, float], supply: float, valid: bool):
    """The model accepts the same flows as a check without a solver."""
    data = line(supply, **limits)
    assert can_carry(data) == valid
    assert is_valid(data) == valid


@pytest.mark.parametrize(("supply", "valid"), [(970, True), (975, False)])
def test_reversed_pipe(supply: float, valid: bool):
    """The direction of a pipe in the data doesn't matter. The speed is the limit."""
    data = line(supply, first=40, last=1)
    pipes = data.pipes.rename(columns={"start": "end", "end": "start"})
    assert is_valid(dataclasses.replace(data, pipes=pipes)) == valid


def test_closed_station():
    """Without a flow, both sides of a closed station can have any pressure."""
    assert is_valid(line(0, first=30, last=60))


def test_data():
    """Values from the files of GasLib, and from its GAMS models."""
    data = load("GasLib-40")
    assert data.nodes.loc["source_1"].to_list() == [725, 1.01325, 81.01325]
    assert data.nodes.loc["sink_1", "supply"] == -75
    assert data.nodes.loc["innode_1", "supply"] == 0
    assert data.pipes.loc["pipe_1"].to_list() == [
        "source_1",
        "sink_3",
        pytest.approx(13071.0852297),
        1.0,
        5e-5,
    ]
    station = data.stations.loc["compressorStation_1"]
    assert station.to_list() == ["innode_6", "sink_25", 31.01325, 71.01325]
    # The limits are from the published GAMS model of each network
    assert data.compressor.to_dict() == {
        "min_ratio": 1.0621,
        "max_ratio": 1.53409,
        "min_flow_rate": 3.3366073321,
        "max_flow_rate": 14.967797374,
        "max_flow": 768.38332,
        "min_power": 388.91251,
        "max_power": 7597.50166,
        "compressibility": pytest.approx(0.8903402489508442),
        "surge_after": 0,
        "surge_before": 0,
    }

    data = load("GasLib-135")
    assert data.nodes.loc["source_1", "supply"] == 660
    assert data.pipes.loc["pipe_1", ["start", "end"]].to_list() == [
        "source_3",
        "sink_22",
    ]
    assert data.compressor.to_dict() == {
        "min_ratio": 1.0341,
        "max_ratio": 1.82772,
        "min_flow_rate": 0.6697476794,
        "max_flow_rate": 16.5015675248,
        "max_flow": 941.16633,
        "min_power": 124.46572,
        "max_power": 7439.53416,
        "compressibility": pytest.approx(0.890463712291693),
        **{key: pytest.approx(value) for key, value in SURGE.items()},
    }


def test_gaslib_40():
    data = load("GasLib-40")
    assert data.nodes["supply"].sum() == 0
    assert data.nodes["supply"].abs().sum() == 2 * 2175
    assert (len(data.pipes), len(data.stations)) == (39, 6)
    assert is_valid(data)


def test_gaslib_40_too_much():
    """SBB finds no plan for twice the flow.

    SBB uses a local solver, so this is no proof. It shows that the model doesn't
    accept everything.
    """
    data = load("GasLib-40")
    nodes = data.nodes.assign(supply=2 * data.nodes["supply"])
    assert not is_valid(dataclasses.replace(data, nodes=nodes))


@pytest.mark.full_license
def test_gaslib_135():
    data = load("GasLib-135")
    assert (len(data.pipes), len(data.stations)) == (141, 29)
    assert is_valid(data)
