import gamspy as gp
import numpy as np
import pytest

from common.reference import Bounded
from minlplib.crystal_structure.data_loader import load
from minlplib.crystal_structure.gamspy_model import build_model, find_signs, solve


def test_crystal_structure():
    data = load()
    signs = find_signs(data)
    model = build_model(data, signs)
    solve(model, work=1500)
    assert model.status in (gp.ModelStatus.Integer, gp.ModelStatus.OptimalGlobal)
    # Better than the published solution
    reference = Bounded(0, 0.0870776, "MINLPLib, densitymod")
    assert reference.matches(model.objective_value)
    assert 0.0340 < model.objective_estimation < model.objective_value

    place = model.container["place"].toDict()
    atoms = [(point, element) for (point, element), x in place.items() if x > 0.5]
    points = [point for point, _ in atoms]
    assert len(set(points)) == len(points)
    electrons = {"C": 6, "N": 7, "O": 8}
    for element, most in {"C": 53, "N": 1, "O": 7}.items():
        assert sum(e == element for _, e in atoms) <= most

    # The published objective compares the sizes and doesn't know the signs.
    reflections = sum(electrons[e] * data.wave.loc[point] for point, e in atoms)
    errors = (reflections.abs() - data.amplitude).abs()
    assert errors.sum() / data.amplitude.sum() == pytest.approx(model.objective_value)
    assert (np.sign(reflections) == signs).all()


def test_data():
    data = load()
    assert data.wave.shape == (384, 105)
    assert data.amplitude.sum() == pytest.approx(318.95)
    # The factor is the square root of 4 times the sum of the squares over all atoms.
    factor = (4 * (53 * 36 + 49 + 7 * 64)) ** 0.5
    wave = data.wave * factor
    assert wave.sum().sum() == pytest.approx(1471.023)
    assert wave.abs().sum().sum() == pytest.approx(62175.612)
    assert wave.abs().max().max() == pytest.approx(4)
