import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from cops.isomerization_of_alpha_pinene.data_loader import Data, load
from cops.isomerization_of_alpha_pinene.gamspy_model import build_model

REPORT = "COPS 3.0, Table 5.2, https://www.mcs.anl.gov/~more/cops/cops3.pdf"


def find_error(data: Data, rate: dict[str, float]) -> float:
    """Return the squared error for these rates, from the exact solution.

    The differential equation is y' = A y. In terms of the eigenvectors of A, every part
    of the solution grows or shrinks on its own.
    """
    substances = list(data.start.index)
    time, substance, amount = data.measured.columns
    measured = data.measured.pivot(index=time, columns=substance, values=amount)
    matrix = np.zeros((5, 5))
    for reaction, old, new in data.reactions.itertuples(index=False, name=None):
        source, target = substances.index(old), substances.index(new)
        matrix[source, source] -= rate[reaction]
        matrix[target, source] += rate[reaction]
    values, vectors = np.linalg.eig(matrix)
    parts = np.linalg.solve(vectors, data.start.to_numpy(dtype=float))
    exact = np.array(
        [(vectors @ (np.exp(values * t) * parts)).real for t in measured.index]
    )
    return ((exact - measured[substances].to_numpy()) ** 2).sum()


def test_load():
    data = load(40)
    assert data.grid.width == pytest.approx(910.5)
    assert data.grid.interval_of["interval"].tolist() == [1, 3, 5, 8, 11, 16, 24, 39]
    assert len(data.measured) == 40
    assert data.measured.iloc[-1].tolist() == [36420, "dimer", 25.7]


@pytest.mark.parametrize(
    "intervals", [40, pytest.param(100, marks=pytest.mark.full_license)]
)
def test_isomerization_of_alpha_pinene(intervals):
    data = load(intervals)
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(19.8721, REPORT).matches(model.objective_value)

    # The exact solution of the differential equation has the same error.
    rate = model.container["rate"].toDict()
    error = find_error(data, rate)
    assert error == pytest.approx(model.objective_value, rel=1e-5)
    # Changing any of the rates makes it larger.
    for reaction, value in rate.items():
        assert find_error(data, rate | {reaction: 0.99 * value}) > error
        assert find_error(data, rate | {reaction: 1.01 * value}) > error
