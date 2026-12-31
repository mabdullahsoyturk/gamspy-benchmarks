import gamspy as gp
import pytest

from miplib.pythagorean_triples.data_loader import get_triples, load
from miplib.pythagorean_triples.gamspy_model import build_model, get_red


@pytest.mark.parametrize(
    "limit", [200, 1000, pytest.param(3000, marks=pytest.mark.full_license)]
)
def test_pythagorean_triples(limit: int):
    data = load(limit)
    model = build_model(data)
    model.solve(solver="CPLEX")
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    red = get_red(model, data)
    for triple in get_triples(limit):
        assert 1 <= len(red.intersection(triple)) <= 2


def test_triples():
    """Count the triples in another way, with a loop over all numbers."""
    squares = {n**2 for n in range(1, 101)}
    expected = [
        (a, b) for a in range(1, 101) for b in range(a, 101) if a**2 + b**2 in squares
    ]
    assert [triple[:2] for triple in get_triples(100)] == expected
    assert len(expected) == 52


def test_size():
    """MIPLIB's instance has 3,740 numbers, and two constraints for each triple."""
    data = load(7824)
    assert len({number for triple in data.triples for number in triple}) == 3740
    assert 2 * len(data.triples) == 14652
