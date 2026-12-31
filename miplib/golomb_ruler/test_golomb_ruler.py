from itertools import combinations

import gamspy as gp
import pytest

from common.reference import Proven, Published
from miplib.golomb_ruler.gamspy_model import build_model, get_simple_ruler, solve

MIPLIB = "MIPLIB 2017, ghoulomb4-9-10i"


def get_distances(ruler: list[int]) -> list[int]:
    return [two - one for one, two in combinations(ruler, 2)]


def exists(marks: int, length: int) -> bool:
    """Try all positions of the marks between the first and the last one."""
    return any(
        len(set(get_distances([0, *middle, length]))) == marks * (marks - 1) // 2
        for middle in combinations(range(1, length), marks - 2)
    )


def get_shortest(marks: int) -> int:
    return next(length for length in range(1, 100) if exists(marks, length))


@pytest.mark.parametrize(
    ("marks", "reference"),
    [
        (3, Proven(get_shortest(3), "all rulers")),
        (5, Proven(get_shortest(5), "all rulers")),
        (7, Proven(get_shortest(7), "all rulers")),
        (9, Published(44, MIPLIB)),
    ],
)
def test_golomb_ruler(marks: int, reference: Proven | Published):
    model = build_model(marks)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1
    assert reference.matches(model.objective_value)

    ruler = [round(mark) for mark in model.container["position"].toDense()]
    assert len(ruler) == marks
    assert ruler[0] == 0
    assert ruler[-1] == reference.value
    assert ruler == sorted(ruler)
    distances = get_distances(ruler)
    assert len(set(distances)) == len(distances)


def test_simple_ruler():
    ruler = get_simple_ruler(9)
    assert ruler == [0, 1, 3, 7, 12, 20, 30, 44, 65]
    assert len(set(get_distances(ruler))) == 36
