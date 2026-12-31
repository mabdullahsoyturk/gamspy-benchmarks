import gamspy as gp
import pytest

from minlplib.particle_control.data_loader import Data, load
from minlplib.particle_control.gamspy_model import build_model


def find_best_line(data: Data) -> float:
    """Return the best objective if the particle stays on the x-axis.

    It goes at full force up to a point in time, and then the force is turned around.
    Only the force of one step can be between the two.
    """
    step = 1 / data.steps

    def move(forces: list[float]) -> float:
        position, speed = 0.0, data.speed
        for force in forces:
            position += step * speed + step**2 / 2 * force
            speed += step * force
        return data.penalty * speed**2 - position**2

    values = []
    for turn in range(data.steps + 1):
        for part in range(-100, 101):
            rest = [-1.0] * (data.steps - turn)
            values.append(move([1.0] * turn + [part / 100] + rest))
    return min(values)


def check(model: gp.Model, data: Data) -> None:
    """Move the particle with the forces of the solution."""
    m = model.container
    position, speed, force = (m[n].toDict() for n in ("position", "speed", "force"))
    step = 1 / data.steps
    at, fast = [0.0, 0.0], [data.speed, 0.0]
    for t in range(data.steps + 1):
        push = [force[str(t), axis] for axis in "xy"]
        assert push[0] ** 2 + push[1] ** 2 <= 1 + 1e-6
        for a, axis in enumerate("xy"):
            at[a] += step * fast[a] + step**2 / 2 * push[a]
            fast[a] += step * push[a]
            assert position[str(t + 1), axis] == pytest.approx(at[a], abs=1e-6)
            assert speed[str(t + 1), axis] == pytest.approx(fast[a], abs=1e-6)
    objective = data.penalty * sum(v**2 for v in fast) - sum(x**2 for x in at)
    assert objective == pytest.approx(model.objective_value, abs=1e-6)


@pytest.mark.parametrize("steps", [10, 100])
def test_particle_control(steps: int):
    data = load(steps)
    model = build_model(data)
    model.solve(solver="CONOPT")
    assert model.status == gp.ModelStatus.OptimalLocal
    assert model.objective_value == pytest.approx(find_best_line(data), rel=1e-4)
    check(model, data)


@pytest.mark.global_solver
def test_global_optimum():
    data = load(10)
    model = build_model(data)
    model.solve(solver="SCIP", options=gp.Options(relative_optimality_gap=1e-5))
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert model.objective_value == pytest.approx(find_best_line(data), rel=1e-4)
    check(model, data)
