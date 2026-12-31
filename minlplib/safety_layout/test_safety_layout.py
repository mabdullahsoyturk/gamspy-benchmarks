from dataclasses import replace
from itertools import combinations

import gamspy as gp
import pytest

from common.reference import Published
from minlplib.safety_layout.data_loader import Data, load
from minlplib.safety_layout.gamspy_model import build_model, solve

COSTS = {"slay04m": 9859.659708, "slay05m": 22664.67865, "slay10m": 129579.8838}


def check(data: Data, model: gp.Model):
    place = model.container["place"].toDict()
    cost = 0
    for unit, row in data.units.iterrows():
        x, y = place[str(unit), "x"], place[str(unit), "y"]
        assert row["length"] / 2 - 1e-6 <= x <= data.area - row["length"] / 2 + 1e-6
        assert row["width"] / 2 - 1e-6 <= y <= data.area - row["width"] / 2 + 1e-6
        squared = (x - row["safe_x"]) ** 2 + (y - row["safe_y"]) ** 2
        cost += row["moving_cost"] * squared
    prices = data.connections.set_index(["unit_1", "unit_2"])["cost"]
    for first, second in combinations(data.units.index, 2):
        gaps = {
            axis: abs(place[str(first), axis] - place[str(second), axis])
            for axis in ("x", "y")
        }
        both = (data.units.loc[first] + data.units.loc[second]) / 2
        assert gaps["x"] >= both["length"] - 1e-5 or gaps["y"] >= both["width"] - 1e-5
        cost += prices[first, second] * sum(gaps.values())
    assert cost == pytest.approx(model.objective_value, rel=1e-7)


@pytest.mark.parametrize(("name", "reference"), COSTS.items())
def test_safety_layout(name: str, reference: float):
    data = load(name)
    model = build_model(data)
    solve(model)
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert Published(reference, f"MINLPLib, {name}").matches(model.objective_value)
    assert model.objective_value == pytest.approx(reference, abs=0.01)
    check(data, model)


def test_area():
    areas = [load(f"slay{units:02}m").area for units in range(4, 11)]
    assert areas == [30, 30, 30, 40, 40, 40, 40]


def test_small_area():
    # In an area this small, the units can't all stay at their best places.
    small = replace(load("slay05m"), area=11)
    model = build_model(small)
    solve(model)
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert model.objective_value > COSTS["slay05m"] + 1
    check(small, model)
