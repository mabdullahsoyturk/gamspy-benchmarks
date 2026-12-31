from dataclasses import replace
from itertools import combinations, pairwise
from math import exp, log10

import pytest

from minlplib.homogeneous_azeotropes.data_loader import Data, load
from minlplib.homogeneous_azeotropes.gamspy_model import find_azeotropes

# The point that the handbook gives as the start of `ex14.2.1`
TERNARY = {"acetone": 0.272, "methyl acetate": 0.465, "temperature": 54.254}


def get_pressures(data: Data, x: dict[str, float], temperature: float) -> dict:
    """Pressure of each component in the vapor, divided by its fraction."""
    wilson = data.wilson
    around = {i: sum(wilson.loc[i, j] * x[j] for j in x) for i in x}
    pressures = {}
    for i in x:
        a, b, c = data.antoine.loc[i]
        activity = exp(1 - sum(wilson.loc[j, i] * x[j] / around[j] for j in x))
        pressures[i] = activity / around[i] * 10 ** (a - b / (temperature + c))
    return pressures


def get_boiling_point(data: Data, x: dict[str, float]) -> float:
    low, high = 0, 100
    while high - low > 1e-10:
        middle = (low + high) / 2
        pressures = get_pressures(data, x, middle)
        if sum(x[i] * pressures[i] for i in x) > data.pressure:
            high = middle
        else:
            low = middle
    return low


def test_homogeneous_azeotropes():
    data = load()
    found = {}
    for point in find_azeotropes(data):
        temperature = point.pop("temperature")
        found[tuple(point)] = (point, temperature)
        assert sum(point.values()) == pytest.approx(1)
        for pressure in get_pressures(data, point, temperature).values():
            assert pressure == pytest.approx(data.pressure, rel=1e-5)
    pairs = list(combinations(data.wilson.index, 2))
    assert set(found) == {*pairs, tuple(data.wilson.index)}

    point, temperature = found[tuple(data.wilson.index)]
    for name in ("acetone", "methyl acetate"):
        assert point[name] == pytest.approx(TERNARY[name], abs=1e-3)
    assert temperature == pytest.approx(TERNARY["temperature"], abs=1e-3)

    # The boiling point of a pair has its only minimum or maximum at the azeotrope.
    for pair in pairs:
        points = [
            get_boiling_point(data, {pair[0]: share / 200, pair[1]: 1 - share / 200})
            for share in range(1, 200)
        ]
        rises = [later > earlier for earlier, later in pairwise(points)]
        turns = [
            position + 2
            for position in range(len(rises) - 1)
            if rises[position] != rises[position + 1]
        ]
        assert len(turns) == 1
        assert turns[0] / 200 == pytest.approx(found[pair][0][pair[0]], abs=0.006)


def test_boiling_points():
    # Known boiling points of the pure liquids
    data = load()
    boiling = {"acetone": 56.1, "methyl acetate": 56.9, "methanol": 64.7}
    for name, temperature in boiling.items():
        a, b, c = data.antoine.loc[name]
        assert b / (a - log10(760)) - c == pytest.approx(temperature, abs=0.3)


def test_lower_pressure():
    # Liquids boil at a lower temperature if the pressure is lower.
    pressure = 400
    data = replace(load().select(["acetone", "methanol"]), pressure=pressure)
    (point,) = find_azeotropes(data)
    temperature = point.pop("temperature")
    assert temperature < 40
    for value in get_pressures(data, point, temperature).values():
        assert value == pytest.approx(pressure, rel=1e-5)
