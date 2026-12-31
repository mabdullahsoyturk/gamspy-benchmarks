import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from cops.marine_population_dynamics.data_loader import Data, load
from cops.marine_population_dynamics.gamspy_model import build_model

REPORT = "COPS 3.0, Table 6.2, https://www.mcs.anl.gov/~more/cops/cops3.pdf"


def find_error(
    data: Data, growth: np.ndarray, death: np.ndarray, start: np.ndarray
) -> float:
    """Return the squared error for these rates, from the exact solution.

    The differential equation is y' = A y. In terms of the eigenvectors of A, every part
    of the solution grows or shrinks on its own.
    """
    time, stage, count = data.measured.columns
    measured = data.measured.pivot(index=time, columns=stage, values=count)
    matrix = np.diag(growth[:-1], -1) - np.diag(growth + death)
    values, vectors = np.linalg.eig(matrix)
    parts = np.linalg.solve(vectors, start)
    exact = [(vectors @ (np.exp(values * t) * parts)).real for t in measured.index]
    return ((np.array(exact) - measured[data.stages].to_numpy()) ** 2).sum()


def test_load():
    data = load(60)
    assert data.stages == ["1", "2", "3", "4", "5", "6", "7", "8"]
    assert len(data.measured) == 21 * 8
    assert data.measured.iloc[0].tolist() == [0, "1", 20000]
    assert data.measured.iloc[-1].tolist() == [10, "8", 5566]
    # One collocation point in each interval, and measurements every half unit of time
    assert len(data.grid.to_end) == 1
    assert data.grid.interval_of["interval"].tolist() == [*range(0, 60, 3), 59]


@pytest.mark.parametrize(
    ("intervals", "value"),
    [
        (60, 1.97462e7),
        pytest.param(100, 1.97462e7, marks=pytest.mark.full_license),
        pytest.param(200, 1.97464e7, marks=pytest.mark.full_license),
    ],
)
def test_marine_population_dynamics(intervals, value):
    data = load(intervals)
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(value, REPORT).matches(model.objective_value)

    # The exact solution of the differential equation has almost the same error.
    growth, death, animals = (
        model.container[name].toDense() for name in ("growth", "death", "animals")
    )
    assert growth[-1] == 0
    assert min(*growth, *death) >= 0
    error = find_error(data, growth, death, animals[0])
    assert error == pytest.approx(model.objective_value, rel=1e-3)
