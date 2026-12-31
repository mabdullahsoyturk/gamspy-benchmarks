from itertools import combinations

import gamspy as gp
import pytest

from common.reference import Published
from miplib.independent_set.data_loader import load
from miplib.independent_set.gamspy_model import build_model, get_words, solve


def get_edges(name: str) -> set[tuple[str, str]]:
    return {
        pair
        for _, group in load(name).groupby("received")
        for pair in combinations(sorted(group["sent"]), 2)
    }


@pytest.mark.parametrize(
    ("name", "size"),
    [
        ("1dc.64", 10),
        ("1dc.128", 16),
        ("1dc.256", 30),
        ("2dc.128", 5),
        ("2dc.512", 11),
        ("1tc.64", 20),
        ("1tc.512", 110),
        ("1et.64", 18),
        ("1et.128", 28),
        ("1zc.128", 18),
        ("1zc.256", 36),
    ],
)
def test_independent_set(name: str, size: int):
    model = build_model(load(name))
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation < model.objective_value + 1
    assert Published(size, "[2] in the README", integer=True).matches(
        model.objective_value
    )
    words = get_words(model)
    assert len(words) == size
    assert not get_edges(name).intersection(combinations(sorted(words), 2))


def test_binary_code():
    """All words of the code must differ in at least five bits."""
    model = build_model(load("cod105"))
    # CPLEX finds the published value quickly. The proof takes longer.
    solve(model, time_limit=10)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert Published(12, "MIPLIB 2017, cod105", integer=True).matches(
        model.objective_value
    )
    words = get_words(model)
    assert len(words) == 12
    for one, two in combinations(words, 2):
        assert (int(one, 2) ^ int(two, 2)).bit_count() >= 5


@pytest.mark.parametrize(
    ("name", "edges"),
    [
        ("1dc.64", 543),
        ("1dc.256", 3839),
        ("2dc.128", 5173),
        ("1tc.64", 192),
        ("1et.64", 264),
        ("1zc.128", 1120),
    ],
)
def test_edges(name: str, edges: int):
    """The files of Sloane have as many edges. `1zc.128` lists each of them twice."""
    assert len(get_edges(name)) == edges
