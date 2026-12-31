import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from minlplib.parabolic_boundary_control.gamspy_model import (
    CONTROL_COST,
    DURATION,
    build_model,
    solve,
)

PUBLISHED = 0.00051332  # for 200 intervals


def simulate(heat: np.ndarray) -> np.ndarray:
    """Return the temperatures for these heatings, one step after the other."""
    n = len(heat)
    width, step = 1 / n, DURATION / n
    curvature = np.zeros((n + 1, n + 1))
    for point in range(1, n):
        curvature[point, point - 1 : point + 2] = [1, -2, 1]
    curvature /= width**2

    rows = [np.zeros(n + 1)]
    for control in heat:
        old = rows[-1]
        matrix = np.eye(n + 1) - step / 2 * curvature
        right = old + step / 2 * curvature @ old
        # The slope at the left end is 0. The one at the right end depends on the
        # squared temperature there, so repeat until it doesn't change (Newton).
        matrix[0, :] = 0
        matrix[0, :3] = [3, -4, 1]
        right[0] = 0
        last = old[n]
        for _ in range(20):
            matrix[n, :] = 0
            matrix[n, n - 2 :] = np.array([1, -4, 3]) / (2 * width)
            matrix[n, n] += 2 * last
            right[n] = control + last**2
            new = np.linalg.solve(matrix, right)
            last = new[n]
        rows.append(new)
    return np.array(rows)


def get_objective(heat: np.ndarray, last: np.ndarray) -> float:
    """Compute the objective from the heatings and the last temperatures."""
    points = np.linspace(0, 1, len(last))
    error = np.trapezoid((last - (1 - points**2) / 2) ** 2, points)
    effort = (sum(heat**2) - heat[-1] ** 2 / 2) * DURATION / len(heat)
    return (error + CONTROL_COST * effort) / 2


def check(model: gp.Model) -> np.ndarray:
    heat = model.container["heat"].toDense()[1:]
    limits = model.container["heat"].records[["lower", "upper"]]
    assert (limits == [-1, 1]).all(axis=None)
    limits = model.container["y"].records[["lower", "upper"]]
    assert (limits[model.container["y"].records["t"] != "0"] == [0, 1]).all(axis=None)
    assert abs(heat).max() <= 1 + 1e-9
    temperatures = simulate(heat)
    assert temperatures.min() >= -1e-6
    assert temperatures.max() <= 1
    assert temperatures == pytest.approx(model.container["y"].toDense(), abs=2e-6)
    objective = get_objective(heat, temperatures[-1])
    assert objective == pytest.approx(model.objective_value, abs=1e-8)
    return heat


@pytest.mark.parametrize("intervals", [10, 20])
def test_small_grid(intervals: int):
    model = build_model(intervals)
    solve(model)
    assert model.status == gp.ModelStatus.OptimalGlobal
    heat = check(model)
    if intervals == 20:
        # This grid already has nearly the value of the published grid.
        assert model.objective_value == pytest.approx(PUBLISHED, rel=0.005)

    # Small changes of the heating don't make it better.
    random = np.random.default_rng(1)
    for _ in range(100):
        other = np.clip(heat + random.normal(0, 0.02, intervals), -1, 1)
        value = get_objective(other, simulate(other)[-1])
        assert value > model.objective_value - 1e-8


@pytest.mark.full_license
def test_published_grid():
    model = build_model(200)
    solve(model)
    assert model.status == gp.ModelStatus.OptimalGlobal
    reference = Published(PUBLISHED, "MINLPLib, parabol5_2_2")
    assert reference.matches(model.objective_value)
    assert model.objective_value == pytest.approx(PUBLISHED, abs=6e-9)
    check(model)
