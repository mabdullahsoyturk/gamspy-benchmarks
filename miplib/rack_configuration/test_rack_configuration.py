from dataclasses import replace

import gamspy as gp
import pytest

from common.reference import Proven, Published
from miplib.rack_configuration.data_loader import Data, load
from miplib.rack_configuration.gamspy_model import build_model, solve

PARTS = {"ElementA": 1, "ElementB": 2, "ElementC": 3, "ElementD": 4}
MODULES = dict(
    zip(PARTS, ["ModuleI", "ModuleII", "ModuleIII", "ModuleIV"], strict=True)
)
INFEASIBLE = (
    gp.ModelStatus.InfeasibleGlobal,
    gp.ModelStatus.IntegerInfeasible,
    gp.ModelStatus.InfeasibleNoSolution,
)


def check(data: Data, reference: Proven | Published):
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1 + 1e-6
    assert reference.matches(model.objective_value)

    m = model.container
    levels = m["number"].records.set_index("c")["level"]
    number = {name: round(level) for name, level in levels.items()}
    modules = m["place"].records.set_index(["k", "f"])["level"].unstack().round()

    total = [number[name] for name in ("Element", "Module", "Frame", "Rack")]
    assert 1 + sum(total) == round(model.objective_value) <= data.most_objects
    for name, (low, high) in data.limits.items():
        assert low <= number[name] <= high
    assert number["Frame"] == 4 * number["RackSingle"] + 8 * number["RackDouble"]
    assert number["Rack"] == number["RackSingle"] + number["RackDouble"]
    assert number["Element"] == sum(number[element] for element in PARTS)
    assert number["Module"] == modules.to_numpy().sum()
    assert (modules.sum() > 0).sum() <= number["Frame"]
    assert modules.sum().max() <= 6
    for element, needs in PARTS.items():
        # Each frame has all modules of its elements.
        assert (modules.loc[MODULES[element]] % needs == 0).all()
        assert modules.loc[MODULES[element]].sum() == needs * number[element]
    assert (modules.loc["ModuleV"][modules.loc["ModuleII"] > 0] > 0).all()


def test_default_instance():
    # Six elements of type A need one module each. The other objects are the
    # configuration, one rack and its four frames.
    check(load(), Proven(1 + 6 + 6 + 1 + 4, "by hand", integer=True))


@pytest.mark.parametrize(
    ("name", "best"),
    [
        ("030_ea4_cc", 1 + 4 + 4 + 1 + 4),
        # Three elements of type B fill a frame, but one module of type V is needed too.
        # So eight modules of type II need two frames with one of type V.
        ("030_mii8_cc", 1 + 4 + 8 + 2 + 1 + 4),
        ("050_e5", 1 + 5 + 5 + 1 + 4),
        ("050_r1", 1 + 1 + 4),
        ("100_r1", 1 + 1 + 4),
    ],
)
def test_other_instances(name: str, best: int):
    check(load(name), Proven(best, "by hand", integer=True))


@pytest.mark.parametrize(
    ("limits", "best"),
    [
        # Two racks with four frames would need another rack.
        ({"Frame": (8, 8)}, 1 + 1 + 8),
        ({"Frame": (8, 8), "RackDouble": (0, 0)}, 1 + 2 + 8),
        # A frame has space for only one of these elements, so five frames are needed.
        ({"ElementD": (5, 5)}, 1 + 5 + 20 + 1 + 8),
        # The same modules could fill four frames without gaps.
        ({"ElementC": (8, 8)}, 1 + 8 + 24 + 1 + 4),
        # With two elements of type B and one of type V, a frame has one free place.
        (
            {"ElementB": (8, 8), "ElementA": (4, 4), "Frame": (4, 4)},
            1 + 12 + 16 + 4 + 4 + 1 + 4,
        ),
    ],
)
def test_frames(limits: dict[str, tuple[int, int]], best: int):
    data = load()
    data = replace(data, limits=data.limits | {"Element": (0, 60)} | limits)
    data.most_objects = 60
    data.limits = {
        name: (low, 60 if high == 30 else high)
        for name, (low, high) in data.limits.items()
    }
    check(data, Proven(best, "by hand", integer=True))


@pytest.mark.parametrize("name", ["030_f7", "030_f7_cc"])
def test_no_configuration(name: str):
    # Racks have four or eight frames, so there can't be seven.
    model = build_model(load(name))
    solve(model)
    assert model.status in INFEASIBLE


@pytest.mark.parametrize(("most_objects", "possible"), [(18, True), (17, False)])
def test_limit(most_objects: int, possible: bool):
    model = build_model(replace(load(), most_objects=most_objects))
    solve(model)
    assert (model.status in INFEASIBLE) != possible


def test_data():
    data = load()
    assert data.most_objects == 30
    assert len(data.limits) == 16
    assert data.limits["Element"] == (6, 6)
    assert data.limits["RackSingle"] == (0, 30)
    data = load("050_e5")
    assert (data.most_objects, data.limits["Element"]) == (40, (5, 5))
