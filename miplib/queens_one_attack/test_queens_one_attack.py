from itertools import combinations

import gamspy as gp
import pytest

from common.reference import Proven, Published
from miplib.queens_one_attack.gamspy_model import build_model, get_queens, solve


@pytest.mark.parametrize(
    ("size", "reference"),
    [
        (8, Published(10, "[2] in the README", integer=True)),
        (12, Proven(16, "the bound 4n/3 in the README", integer=True)),
        pytest.param(
            30,
            Published(40, "MIPLIB 2017, queens-30", integer=True),
            marks=pytest.mark.full_license,
        ),
    ],
)
def test_queens(size: int, reference: Published | Proven):
    model = build_model(size)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation < model.objective_value + 1
    assert reference.matches(model.objective_value)

    queens = get_queens(model)
    assert len(set(queens)) == reference.value
    attacks = dict.fromkeys(queens, 0)
    for one, two in combinations(queens, 2):
        down, right = one[0] - two[0], one[1] - two[1]
        if down == 0 or right == 0 or abs(down) == abs(right):
            attacks[one] += 1
            attacks[two] += 1
    assert max(attacks.values()) <= 1
