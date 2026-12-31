import gamspy as gp
import pytest

from common.reference import Published
from minlplib.spring_control.data_loader import load
from minlplib.spring_control.gamspy_model import build_model


@pytest.mark.parametrize(
    ("steps", "reference"),
    [
        (10, 340.6053),
        (40, 253.2756),
        (100, 237.2764),
        pytest.param(400, 229.573, marks=pytest.mark.full_license),
    ],
)
def test_spring_control(steps: int, reference: float):
    data = load(steps)
    model = build_model(data)
    model.solve(solver="CONOPT")
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(reference, "CUTEst, OPTCDEG2").matches(model.objective_value)

    # Move the mass with the forces of the solution.
    position, speed, force = (
        list(model.container[name].toDict().values())
        for name in ("position", "speed", "force")
    )
    assert (position[0], speed[0], speed[-1]) == (data.start, 0, 0)
    step = data.time / steps
    for t in range(steps):
        pull = force[t] - data.spring * position[t] - data.damping * speed[t] ** 2
        assert position[t + 1] == pytest.approx(position[t] + step * speed[t], abs=1e-6)
        assert speed[t + 1] == pytest.approx(speed[t] + step * pull, abs=1e-6)
    assert min(speed) >= data.least_speed
    assert max(abs(f) for f in force[:-1]) <= data.most_force
    objective = step / 2 * sum(x**2 for x in position)
    assert objective == pytest.approx(model.objective_value, abs=1e-6)
