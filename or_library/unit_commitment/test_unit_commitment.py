from dataclasses import replace
from itertools import combinations, product

import gamspy as gp
import numpy as np
import pandas as pd
import pytest

from common.reference import Proven
from or_library.unit_commitment.data_loader import Data, load, parse
from or_library.unit_commitment.gamspy_model import build_model, get_schedule, show

HOURS = 3  # of the random problems
FULL = pytest.mark.full_license
LARGE = [pytest.mark.download, FULL]


def follows_times(unit: pd.Series, states: list[bool]) -> bool:
    """Check the shortest times on and off, with the hours before the first one."""
    before = [unit["status"] > 0] * int(abs(unit["status"]))
    states = [*before, *states]
    changes = [k for k in range(1, len(states)) if states[k] != states[k - 1]]
    # The last state may go on after the last hour, so its time isn't checked.
    return all(
        end - begin >= unit["min_up" if states[begin] else "min_down"]
        for begin, end in zip([0, *changes], changes, strict=False)
    )


def get_limits(unit: pd.Series, states: list[bool]) -> list[tuple[np.ndarray, float]]:
    """Return the limits row @ power <= value of a thermal unit with these states."""
    limits = []
    rows = np.eye(len(states))
    before, was_on, first = np.zeros(len(states)), unit["status"] > 0, unit["power"]
    for row, is_on in zip(rows, states, strict=True):
        limits.append((row, unit["max_power"] * is_on))
        limits.append((-row, -unit["min_power"] * is_on))
        up = unit["ramp_up"] if was_on else unit["min_power"]
        down = unit["ramp_down"] if is_on else unit["min_power"]
        limits.append((row - before, up + first))
        limits.append((before - row, down - first))
        before, was_on, first = row, is_on, 0.0
    return limits


def get_cost(data: Data, model: gp.Model) -> float:
    """Check the solution without the equations of the model, and return its cost."""
    schedule = get_schedule(model)
    hours = data.demand["hour"].tolist()
    supply = np.zeros(len(hours))
    cost = 0.0
    for _, unit in data.thermal.iterrows():
        states = [(unit["unit"], t) in schedule for t in hours]
        power = np.array([schedule.get((unit["unit"], t), 0.0) for t in hours])
        assert follows_times(unit, states)
        for row, value in get_limits(unit, states):
            assert row @ power <= value + 1e-2
        starts = [
            a and not b
            for a, b in zip(states, [unit["status"] > 0, *states], strict=False)
        ]
        cost += (unit["quadratic"] * power**2 + unit["linear"] * power).sum()
        cost += unit["constant"] * sum(states) + unit["start_cost"] * sum(starts)
        supply += power
    for _, unit in data.hydro.iterrows():
        flow, spill = (
            np.array([values.get((str(int(unit["unit"])), str(t)), 0.0) for t in hours])
            for values in (
                model.container["flow"].toDict(),
                model.container["spill"].toDict(),
            )
        )
        water = data.inflow.loc[data.inflow["unit"] == unit["unit"], "inflow"]
        volume = unit["volume"] + np.cumsum(water.to_numpy() - flow - spill)
        for values, low, high in (
            (flow, 0, unit["max_flow"]),
            (spill, 0, unit["max_spill"]),
            (volume, unit["min_volume"], unit["max_volume"]),
        ):
            assert (values >= low - 1e-2).all()
            assert (values <= high + 1e-2).all()
        supply += unit["efficiency"] * flow
    assert supply == pytest.approx(data.demand["demand"].to_numpy(), abs=1e-3)
    return cost


def find_lowest(data: Data) -> float:
    """Return the lowest cost, without the model.

    There are two units, and the second one is thermal or hydro. It produces what the
    first one doesn't, so the powers of the first unit are the only unknown numbers. For
    each choice of states, this is a small quadratic problem.
    """
    demand = data.demand["demand"].to_numpy()
    first = data.thermal.iloc[0]
    choices = list(product([False, True], repeat=HOURS))
    lowest = np.inf
    for states in choices:
        if not follows_times(first, states):
            continue
        limits = get_limits(first, states)
        fixed = get_fixed(first, states)
        if len(data.hydro):
            others = [(get_hydro_limits(data), 0.0, 0.0, 0.0)]
        else:
            second = data.thermal.iloc[1]
            others = [
                (
                    get_limits(second, other),
                    get_fixed(second, other),
                    second["quadratic"],
                    second["linear"],
                )
                for other in choices
                if follows_times(second, other)
            ]
        for other_limits, other_fixed, quadratic, linear in others:
            # The power of the second unit is demand - x.
            turned = [(-row, value - row @ demand) for row, value in other_limits]
            square = first["quadratic"] + quadratic
            line = first["linear"] - linear - 2 * quadratic * demand
            rest = (quadratic * demand**2 + linear * demand).sum()
            cost = solve_small(square, line, [*limits, *turned])
            lowest = min(lowest, cost + rest + fixed + other_fixed)
    return lowest


def get_fixed(unit: pd.Series, states: list[bool]) -> float:
    before = [unit["status"] > 0, *states]
    starts = sum(a and not b for a, b in zip(states, before, strict=False))
    return unit["constant"] * sum(states) + unit["start_cost"] * starts


def get_hydro_limits(data: Data) -> list[tuple[np.ndarray, float]]:
    """Return limits for the power of the hydro unit, without its spilled water.

    The water between two hours can't be more than what fits into the basin and what can
    be spilled, and it can't be less than what the turbine uses.
    """
    unit, water = data.hydro.iloc[0], data.inflow["inflow"].to_numpy()
    per_power = 1 / unit["efficiency"]
    limits = []
    for row in np.eye(HOURS):
        limits += [(-row, 0.0), (row * per_power, unit["max_flow"])]
    for begin in range(HOURS):
        low, high = unit["min_volume"], unit["max_volume"]
        if begin == 0:
            low = high = unit["volume"]
        for end in range(begin + 1, HOURS + 1):
            used = np.zeros(HOURS)
            used[begin:end] = per_power
            new = water[begin:end].sum()
            # Even if the basin was full, enough water must be left.
            limits.append((used, high + new - unit["min_volume"]))
            # Even if it was empty and spills all it can, the rest must fit.
            spilled = unit["max_spill"] * (end - begin)
            limits.append((-used, unit["max_volume"] - low - new + spilled))
    return limits


def solve_small(square: float, line: np.ndarray, limits: list) -> float:
    """Minimize the sum of square * x**2 + line * x by trying all sets of met limits."""
    rows = np.array([row for row, _ in limits])
    values = np.array([value for _, value in limits])
    lowest = np.inf
    for count in range(len(line) + 1):
        met = np.array(list(combinations(range(len(rows)), count)), dtype=int)
        a, b = rows[met], values[met]
        if count:
            keep = np.linalg.matrix_rank(a) == count
            a, b = a[keep], b[keep]
        # Go from the lowest point of all to the nearest point that meets these limits.
        start = np.tile(-line / (2 * square), (len(a), 1))
        missing = b - np.einsum("kij,kj->ki", a, start)
        turned = a.transpose(0, 2, 1)
        factor = np.linalg.solve(a @ turned, missing[..., None])
        x = start + (turned @ factor)[..., 0]
        allowed = (x @ rows.T <= values + 1e-7).all(axis=1)
        cost = (square * x**2 + line * x).sum(axis=1)
        lowest = min(lowest, cost[allowed].min(initial=np.inf))
    return lowest


def make_random(seed: int) -> Data:
    """Return a problem with two thermal units, or one thermal and one hydro unit."""
    random = np.random.default_rng(seed)
    with_hydro = seed % 2 == 1
    size = 1 if with_hydro else 2
    status = random.choice([-2, -1, 1, 2], size)
    low = random.integers(10, 20, size)
    high = low + random.integers(10, 40, size)
    ramps = random.integers(8, 25, (2, size))
    thermal = pd.DataFrame(
        {
            "unit": range(size),
            "quadratic": random.uniform(0.01, 0.2, size),
            "linear": random.uniform(2, 10, size),
            "constant": random.integers(20, 100, size),
            "min_power": low,
            "max_power": high,
            "status": status,
            "min_up": random.integers(1, 4, size),
            "min_down": random.integers(1, 4, size),
            "start_cost": random.integers(10, 200, size),
            "power": np.where(status > 0, random.integers(low, high), 0),
            "ramp_up": ramps[0],
            "ramp_down": ramps[1],
        }
    )
    hydro = pd.DataFrame(
        {
            "unit": [0],
            "efficiency": random.uniform(0.8, 1.2, 1),
            "max_flow": random.integers(20, 40, 1),
            "max_spill": random.integers(1, 10, 1),
            "volume": random.integers(30, 50, 1),
            "min_volume": random.integers(5, 20, 1),
            "max_volume": random.integers(50, 55, 1),
        }
    )
    water = [(0, t, random.integers(0, 40)) for t in range(1, HOURS + 1)]
    inflow = pd.DataFrame(water, columns=["unit", "hour", "inflow"])
    demand = random.integers(15, 60, HOURS).astype(float)
    return Data(
        pd.DataFrame({"hour": range(1, HOURS + 1), "demand": demand}),
        thermal,
        hydro if with_hydro else hydro[:0],
        inflow if with_hydro else inflow[:0],
    )


def solve(model: gp.Model) -> float:
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def make_short_peak() -> Data:
    """Return a problem in which unit 1 is only needed in hour 2, but must stay on."""
    data = make_random(0)
    thermal = data.thermal.assign(
        min_power=20,
        max_power=[60, 40],
        constant=[20, 500],
        status=[5, -5],
        min_up=2,
        min_down=1,
        power=[50, 0],
        ramp_up=40,
        ramp_down=40,
    )
    demand = data.demand.assign(demand=[50.0, 80.0, 50.0])
    return replace(data, thermal=thermal, demand=demand)


def make_high_water() -> Data:
    """Return a problem in which too much water forces the thermal unit to stop."""
    data = make_random(1)
    thermal = data.thermal.assign(
        min_power=15,
        max_power=40,
        status=5,
        min_up=1,
        min_down=1,
        power=15,
        constant=20,
        start_cost=500,
    )
    hydro = data.hydro.assign(
        efficiency=1.0, max_flow=30, max_spill=10, volume=50, max_volume=50
    )
    return replace(
        data,
        thermal=thermal,
        hydro=hydro,
        inflow=data.inflow.assign(inflow=[40.0, 30.0, 30.0]),
        demand=data.demand.assign(demand=[30.0, 45.0, 45.0]),
    )


def test_parser():
    data = load("10_0_1_w")
    assert len(data.demand) == 24
    assert data.demand["demand"].iloc[[0, 11]].tolist() == [953.170832, 1453.913382]
    unit = data.thermal.iloc[9]
    assert unit[["quadratic", "linear", "constant"]].tolist() == [
        *(0.002835, 54.346844, 3057.595191),
    ]
    assert unit[["min_power", "max_power", "status"]].tolist() == [84, 323, 9]
    assert unit[["min_up", "min_down"]].tolist() == [14, 12]
    assert unit[["start_cost", "power"]].tolist() == [466.424559, 118.674849]
    assert unit[["ramp_up", "ramp_down"]].tolist() == [101.140357, 99.597226]
    assert data.hydro.empty


SMALL_FILE = """
HorizonLen 2
NumThermal 1
NumHydro 1
NumCascade 0
Loads 1 2
10 20
SpinningReserve 2
0.0 0.0
ThermalSection
0 1 2 3 4 5 -6 7 8 0.0 0.0 2 5 9 9 0.0
RampConstraints 10 11
HydroSection
0 1.5 99 21 22 23 24 25
31 32
HydroCascadeSection
"""


def test_parser_with_hydro():
    data = parse(SMALL_FILE)
    assert data.thermal.iloc[0].tolist() == [*range(6), -6, 7, 8, 9, 0, 10, 11]
    assert data.hydro.iloc[0].tolist() == [0, 1.5, *range(21, 26)]
    assert data.inflow.to_numpy().tolist() == [[0, 1, 31], [0, 2, 32]]


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("NumHydro 1", "NumHydro 2", "number of units"),
        ("NumCascade 0", "NumCascade 1", "no hydro cascades"),
        ("0.0 0.0\nTh", "0.0 0.1\nTh", "no spinning reserve"),
        ("7 8 0.0", "7 8 0.5", "depend on time"),
    ],
)
def test_wrong_file(old, new, message):
    assert old in SMALL_FILE
    with pytest.raises(ValueError, match=message):
        parse(SMALL_FILE.replace(old, new))


# Together, these problems catch a model without any one of its rules.
@pytest.mark.parametrize(
    "data",
    [
        *(make_random(seed) for seed in (17, 52, 56, 66, 86, 91, 148, 179, 180, 318)),
        make_short_peak(),
        make_high_water(),
    ],
)
def test_small_problems(data):
    model = build_model(data)
    lowest = find_lowest(data)
    assert solve(model) == pytest.approx(lowest, rel=1e-5)
    assert get_cost(data, model) == pytest.approx(lowest, rel=1e-5)


@pytest.mark.parametrize(
    ("name", "cost"),
    [
        pytest.param("10_0_1_w", 1944846.2, marks=FULL),
        pytest.param("10_0_2_w", 1356733.5, marks=LARGE),
        pytest.param("20_10_2_w", 2976927.6, marks=LARGE),
    ],
)
def test_proven(name, cost):
    data = load(name)
    model = build_model(data)
    reference = Proven(cost, "our own solve")
    assert reference.matches(solve(model))
    assert reference.matches(get_cost(data, model))


def test_show():
    assert show([1, 2, 3, 7, 9, 10]) == "1-3, 7-7, 9-10"
