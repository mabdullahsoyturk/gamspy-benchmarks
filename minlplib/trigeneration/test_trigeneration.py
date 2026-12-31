import math

import pytest

from common.reference import Published
from minlplib.trigeneration.data_loader import Data, load
from minlplib.trigeneration.gamspy_model import HOURS, build_model, solve

REFERENCE = Published(1001973.08, "MINLPLib, instance heatexch_trigen")
OUR_VALUE = 1005532.29


def find_ends(data: Data, name: str) -> tuple[float, float]:
    """Return the temperatures of a stream or a unit at both ends."""
    for table, columns in (
        (data.hot, ["start", "end"]),
        (data.cold, ["end", "start"]),
        (data.units, ["warm_end", "cool_end"]),
    ):
        if name in table.index:
            return tuple(table.loc[name, columns])
    raise KeyError(name)


def compute_profit(data: Data, m) -> float:
    """Follow the streams through the plant, check every limit, and add up all costs."""
    heat = {key: q for key, q in m["heat"].toDict().items() if q > 1e-3}
    steps = ["steam", "stage_1", "stage_2", "water", "ice"]
    film = {**data.hot["film"], **data.cold["film"], **data.units["film"]}

    # Temperatures at both ends of each step
    warm, cool = {}, {}
    for name, stream in data.hot.iterrows():
        now = stream["start"]
        for step in steps:
            warm[step, name] = now
            now -= (
                sum(q for (k, x, _), q in heat.items() if (k, x) == (step, name))
                / (stream["flow"])
            )
            cool[step, name] = now
        assert now == pytest.approx(stream["end"], abs=1e-4)
    for name, stream in data.cold.iterrows():
        now = stream["start"]
        for step in reversed(steps):
            cool[step, name] = now
            now += (
                sum(q for (k, _, y), q in heat.items() if (k, y) == (step, name))
                / (stream["flow"])
            )
            warm[step, name] = now
        assert now == pytest.approx(stream["end"], abs=1e-4)

    # Heat exchangers. The solver may build one that it doesn't use.
    built = {key for key, value in m["build"].toDict().items() if value > 0.5}
    assert set(heat) <= built
    cost = data.exchanger_fixed * len(built)
    for (step, x, y), q in heat.items():
        ends = [
            side.get((step, x), find_ends(data, x)[e])
            - side.get((step, y), find_ends(data, y)[e])
            for e, side in enumerate((warm, cool))
        ]
        assert min(ends) >= data.least_difference - 1e-4
        # Mean difference of the temperatures (formula of Chen)
        mean = (ends[0] * ends[1] * (ends[0] + ends[1]) / 2) ** (1 / 3)
        size = q * (1 / film[x] + 1 / film[y]) / mean
        cost += data.exchanger_factor * size**data.exchanger_exponent

    # Fuels and sun: the same heat in all months
    area = m["area"].toValue()
    seconds = data.days * 24 * 3600
    fuel, solar = m["fuel"].toDict(), m["solar"].toDict()
    burned = [
        sum(fuel[name, t] for name in data.fuels.index) + solar[t]
        for t in data.days.index
    ]
    assert burned == pytest.approx([burned[0]] * 12)
    for t in data.days.index:
        assert -1e-6 <= solar[t] * seconds[t] <= data.sun[t] * area + 1e-3
        for name in data.available:
            most = data.available.loc[t, name] * data.fuels.loc[name, "heating_value"]
            assert fuel[name, t] * seconds[t] <= most * (1 + 1e-6)
    coal = data.fuels.loc["coal", "emissions"]
    income = 0
    for t in data.days.index:
        cost += data.solar_running * solar[t] * seconds[t]
        income += data.credit * coal * solar[t] * seconds[t]
        for name, row in data.fuels.iterrows():
            cost += row["cost"] * fuel[name, t] * seconds[t]
            income += (
                data.credit * (coal - row["emissions"]) * fuel[name, t] * seconds[t]
            )
    if area > 1e-6:
        cost += data.solar_fixed + data.solar_area * area

    # Power, and the heat that has to go to the cooling water
    def moved(unit: str) -> float:
        return sum(q for key, q in heat.items() if unit in key[1:])

    organic = m["organic_power"].toValue()
    steam = data.steam_efficiency * burned[0]
    assert steam + organic <= data.max_power + 1e-4
    organic_input = organic / data.organic_efficiency
    to_chiller = moved("ice") / data.chiller_efficiency - moved("chiller")
    to_organic = organic_input - moved("organic")
    steam_wasted = burned[0] - steam - moved("steam") - to_chiller - to_organic
    organic_wasted = organic_input - organic - moved("condenser")
    assert min(to_chiller, to_organic, steam_wasted, organic_wasted) >= -1e-3
    cost += data.cooling_cost * (moved("water") + steam_wasted + organic_wasted)
    income += HOURS * (data.steam_gain * steam + data.organic_gain * organic)
    return income - cost


def test_trigeneration():
    """Our best design is better than the published one."""
    data = load()
    model = build_model(data)
    profit = solve(model)
    assert math.isclose(profit, OUR_VALUE, rel_tol=1e-6)
    assert compute_profit(data, model.container) == pytest.approx(profit, abs=5)


def test_published_value():
    """The constants of the source forbid our design, and we get the published value.

    The source turns off the limit on a gap with the largest difference between the
    temperatures of both sides. That is too small if the cold side is the warmer one:
    then it still forbids temperatures, although there is no heat exchanger.
    """
    data = load()
    model = build_model(data)
    m = model.container
    m["slack"].setRecords(
        [
            (
                s,
                h,
                c,
                max(abs(a - b) for a in find_ends(data, h) for b in find_ends(data, c)),
            )
            for s, h, c, _ in m["match"].records.itertuples(index=False)
        ]
    )
    assert REFERENCE.matches(solve(model))


def test_other_units():
    """The costs are also right for a design that uses the other units and the sun.

    The condenser is too cold for the streams of the factory, so C2 starts colder here.
    """
    data = load()
    data.cold.loc["C2", "start"] = 5
    model = build_model(data)
    m = model.container
    design = [
        ("steam", "steam", "C1"),
        ("stage_1", "H1", "organic"),
        ("stage_2", "H1", "chiller"),
        ("steam", "steam", "C2"),
        ("stage_1", "H2", "C2"),
        ("stage_2", "condenser", "C2"),
        ("water", "H1", "water"),
        ("water", "H2", "water"),
        ("ice", "H1", "ice"),
        ("ice", "H2", "ice"),
        ("ice", "H3", "ice"),
    ]
    m["build"].fx[m["match"]] = 0
    for key in design:
        m["build"].fx[key] = 1
        m["heat"].lo[key] = 50
    m["area"].lo[...] = 1000
    m["organic_wasted"].lo[...] = 100
    profit = solve(model, starts=1)
    assert compute_profit(data, m) == pytest.approx(profit, abs=5)


def test_data():
    """Check the sums of all tables, also of numbers that our design doesn't use."""
    data = load()
    kilograms = [610000, 85000, 286000, 286000, 93500, 153000]
    assert data.available.sum().to_list() == kilograms
    assert data.available.loc["6"].to_list() == [
        150000,
        10000,
        23000,
        23000,
        10000,
        15000,
    ]
    assert (data.sun.sum(), data.days.sum()) == (5499495, 365)
    assert data.sun["12"] == 391716
    assert data.units.sum().to_list() == pytest.approx([511, 409, 11.6])
    assert data.units.loc["chiller"].to_list() == [80, 50, 0.5]
    assert data.units.loc["organic"].to_list() == [90, 30, 0.5]
