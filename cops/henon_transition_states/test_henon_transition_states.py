import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from common.transition_states import find_mountain_pass
from cops.henon_transition_states.data_loader import load
from cops.lane_emden_transition_states.gamspy_model import build_model

REPORT = "COPS 3.0, Table 22.2, https://www.mcs.anl.gov/~more/cops/cops3.pdf"


def solve(points: int) -> float:
    data = load(points)
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal

    path = model.container["value"].toDense()
    assert np.all(path[0] == 0)
    assert path[-1] == pytest.approx(data.start[-1])
    steps = np.linalg.norm(np.diff(path, axis=0), axis=1)
    assert steps.max() <= data.max_step * (1 + 1e-6)
    highest = max(data.energy.value(u) for u in path)
    assert highest == pytest.approx(model.objective_value, rel=1e-4)
    return model.objective_value


def test_load():
    data = load(20)
    assert data.start.shape == (22, 270)
    # The path starts and ends with an energy of 0 and has to cross a ridge.
    assert np.all(data.start[0] == 0)
    assert data.energy.value(data.start[-1]) == pytest.approx(0, abs=1e-9)


@pytest.mark.full_license
def test_henon():
    # With few points, the path can step over the ridge, so its highest point is far
    # below the mountain pass.
    values = [solve(points) for points in (10, 20, 40)]
    lowest, _ = find_mountain_pass(load(10).energy)
    assert values == sorted(values)
    assert values[-1] < lowest

    assert Published(75.2141, REPORT).matches(values[1])
    # The solvers in the report found nothing lower than this. We do.
    assert values[0] < 4.26810
    assert values[2] < 125.971
