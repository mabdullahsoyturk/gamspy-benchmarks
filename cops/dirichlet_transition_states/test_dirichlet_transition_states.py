import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from common.transition_states import find_mountain_pass
from cops.dirichlet_transition_states.data_loader import load
from cops.lane_emden_transition_states.gamspy_model import build_model

REPORT = "COPS 3.0, Table 21.2, https://www.mcs.anl.gov/~more/cops/cops3.pdf"


def test_load():
    data = load(20)
    assert data.start.shape == (22, 449)
    # The path starts and ends with an energy of 0 and has to cross a ridge.
    assert np.all(data.start[0] == 0)
    assert data.energy.value(data.start[-1]) == pytest.approx(0, abs=1e-9)
    # The mesh has the area of a circle, and all of it counts with a weight of 1. The
    # nodes on the boundary have a small part of it.
    assert 0.9 * np.pi < data.energy.weight.sum() < np.pi
    # A constant function has no slope, so only its u^2 has an energy. This doesn't hold
    # next to the boundary, where the function falls to 0.
    rows = data.energy.stiffness.sum(axis=1) / data.energy.weight
    assert np.isclose(rows, 1).sum() == 379


@pytest.mark.full_license
@pytest.mark.parametrize(("points", "value"), [(10, 9.33495e-4), (20, 0.0171464)])
def test_dirichlet(points, value):
    data = load(points)
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(value, REPORT).matches(model.objective_value)
    lowest, _ = find_mountain_pass(data.energy)
    assert model.objective_value < lowest

    path = model.container["value"].toDense()
    assert np.all(path[0] == 0)
    assert path[-1] == pytest.approx(data.start[-1])
    steps = np.linalg.norm(np.diff(path, axis=0), axis=1)
    assert steps.max() <= data.max_step * (1 + 1e-6)
    highest = max(data.energy.value(u) for u in path)
    assert highest == pytest.approx(model.objective_value, rel=1e-4)
