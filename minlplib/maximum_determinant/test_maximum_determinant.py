import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from minlplib.maximum_determinant.data_loader import load
from minlplib.maximum_determinant.gamspy_model import (
    OPTIONS,
    build_model,
    find_limit,
)


@pytest.mark.parametrize(("size", "reference"), [(4, 3), (5, 5)])
def test_maximum_determinant(size: int, reference: int):
    model = build_model(load(size))
    model.solve(options=OPTIONS)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    # The solver proves that nothing is better by 1 or more.
    assert model.objective_estimation < model.objective_value + 1
    published = Published(reference, f"MINLPLib, hadamard_{size}", integer=True)
    assert published.matches(model.objective_value)

    entries = np.array(list(model.container["entry"].toDict().values())).round()
    assert set(entries) <= {0, 1}
    matrix = entries.reshape(size, size)
    assert np.linalg.det(matrix) == pytest.approx(reference, abs=1e-6)


def test_limits():
    """A size of 1, 3 or 7 reaches the bound, and the bound is never too low."""
    known = [1, 1, 1, 2, 3, 5, 9, 32, 56, 144]
    limits = [find_limit(size) for size in range(10)]
    assert all(limit >= best for limit, best in zip(limits, known, strict=True))
    assert (limits[1], limits[3], limits[7]) == (1, 2, 32)
