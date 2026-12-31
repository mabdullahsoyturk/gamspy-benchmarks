from itertools import combinations
from math import dist, pi

import gamspy as gp
import pytest

from common.reference import Published
from minlplib.circles_in_rectangle import gamspy_model
from minlplib.circles_in_rectangle.data_loader import load
from minlplib.circles_in_rectangle.gamspy_model import solve


@pytest.mark.parametrize(
    ("name", "waste"),
    [
        ("kall_congruentcircles_c31", 0.643806),
        ("kall_congruentcircles_c32", 1.375856),
        ("kall_congruentcircles_c41", 0.858407),
        ("kall_congruentcircles_c51", 1.073009),
        ("kall_congruentcircles_c72", 1.966314),
        ("kall_circles_c6a", 2.111715),
        ("kall_circles_c8a", 2.540919),
        ("kall_diffcircles_5b", 5.116179),
    ],
)
def test_circles_in_rectangle(name: str, waste: float):
    data = load(name)
    model = solve(data, target=waste * (1 + 1e-5))
    assert Published(waste, f"MINLPLib, {name}").matches(model.objective_value)

    m = model.container
    sides = m["side"].toDense()
    centers = m["center"].toDense()
    for side, largest in zip(sides, data.plate, strict=True):
        assert side <= largest + 1e-6
    for radius, center in zip(data.radii, centers, strict=True):
        for position, side in zip(center, sides, strict=True):
            assert radius - 1e-6 <= position <= side - radius + 1e-6
    circles = list(zip(data.radii, centers, strict=True))
    for (radius, center), (other, place) in combinations(circles, 2):
        assert dist(center, place) >= radius + other - 1e-6
    circle_area = sum(pi * radius**2 for radius in data.radii)
    assert sides.prod() - circle_area == pytest.approx(model.objective_value)


def test_best_of_all_starts(monkeypatch: pytest.MonkeyPatch):
    """Without a target, the result is the best solution and not the last one."""
    monkeypatch.setattr(gamspy_model, "STARTS", 20)
    values = []
    solve_model = gp.Model.solve

    def record(model: gp.Model, *args, **kwargs):
        result = solve_model(model, *args, **kwargs)
        if model.status == gp.ModelStatus.OptimalLocal:
            values.append(model.objective_value)
        return result

    monkeypatch.setattr(gp.Model, "solve", record)
    model = solve(load("kall_diffcircles_5b"))
    assert min(values) < max(values) - 0.1
    assert model.objective_value == pytest.approx(min(values))


def test_plate_limit(monkeypatch: pytest.MonkeyPatch):
    """The plate is too small for three circles in a row, which have less waste."""
    monkeypatch.setattr(gamspy_model, "STARTS", 20)
    model = solve(load("kall_congruentcircles_c32"))
    assert model.objective_value == pytest.approx(1.375856, rel=1e-4)
