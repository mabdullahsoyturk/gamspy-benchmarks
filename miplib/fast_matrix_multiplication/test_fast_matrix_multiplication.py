from itertools import product

import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from miplib.fast_matrix_multiplication.data_loader import Data, load
from miplib.fast_matrix_multiplication.gamspy_model import (
    build_model,
    get_factors,
    get_sum,
    solve,
)


@pytest.mark.full_license
@pytest.mark.parametrize(
    ("name", "errors", "reference"),
    [
        (
            "fastxgemm-n2r7s4t1",
            0,
            Published(42, "MIPLIB 2017, fastxgemm-n2r7s4t1", integer=True),
        ),
        (
            "fastxgemm-n2r6s0t2",
            2,
            Published(230, "MIPLIB 2017, fastxgemm-n2r6s0t2", integer=True),
        ),
    ],
)
def test_fast_matrix_multiplication(name: str, errors: int, reference: Published):
    data = load(name)
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1
    assert reference.matches(model.objective_value)

    factors = get_factors(model, data)
    numbers = sum(np.abs(factor).sum() for factor in factors.values())
    assert 100 * errors + numbers == reference.value

    # Compare with a product of matrices that is computed in the usual way.
    difference = 0
    for i, j in product(range(4), repeat=2):
        first, second = np.eye(4, dtype=int)[[i, j]]
        products = (first @ factors["U"]) * (second @ factors["V"])
        result = (factors["W"] @ products).reshape(2, 2).T
        exact = first.reshape(2, 2) @ second.reshape(2, 2)
        difference += np.abs(result - exact).sum()
    assert difference == errors


def test_tensor():
    """The product of two matrices of size n needs n³ products of numbers."""
    for size in (2, 3):
        data = Data(size=size, symmetric=0, triples=0)
        assert len(data.tensor.drop_duplicates()) == size**3


def test_get_sum():
    """The numbers of the result are counted by columns, the other ones by rows."""
    numbers = np.array([0, 1, -1, 0])
    assert get_sum(numbers, "A", 2) == "A12 - A21"
    assert get_sum(numbers, "C", 2) == "C21 - C12"
    assert get_sum(-numbers, "B", 2) == "- B12 + B21"
