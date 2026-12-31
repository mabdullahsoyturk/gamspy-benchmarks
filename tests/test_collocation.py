import numpy as np
import pytest

from common.collocation import collocation_points, integration_weights, make_grid


def test_collocation_points():
    assert collocation_points(1) == pytest.approx([0.5])
    third = 0.5 * np.sqrt(3 / 5)
    assert collocation_points(3) == pytest.approx([0.5 - third, 0.5, 0.5 + third])


@pytest.mark.parametrize("end", [0.3, 1])
def test_integration_weights(end):
    points = collocation_points(4)
    values = 5 - 6 * points + 8 * points**3
    weights = integration_weights(points, end)
    assert weights @ values == pytest.approx(5 * end - 3 * end**2 + 2 * end**4)


def test_grid():
    # Solve y' = -y with y(0) = 2 from 0 to 4. The solution is 2 * exp(-t).
    grid = make_grid(end=4, intervals=8, points=3, times=[0.9, 1, 4])
    assert grid.width == 0.5
    assert grid.interval_of.to_numpy().tolist() == [[0.9, 1], [1, 2], [4, 7]]
    to_point = grid.to_point.pivot(index="target", columns="point", values="weight")
    to_time = grid.to_time.pivot(index="time", columns="point", values="weight")

    values, slopes = [2.0], []
    for _ in range(8):
        # slope = -(value + to_point @ slope)
        system = np.eye(3) + to_point.to_numpy()
        slopes.append(np.linalg.solve(system, np.full(3, -values[-1])))
        values.append(values[-1] + grid.to_end["weight"] @ slopes[-1])
    assert values == pytest.approx(2 * np.exp(-0.5 * np.arange(9)), rel=1e-6)
    for time, interval in grid.interval_of.itertuples(index=False, name=None):
        value = values[int(interval)] + to_time.loc[time] @ slopes[int(interval)]
        assert value == pytest.approx(2 * np.exp(-time), rel=1e-4)
