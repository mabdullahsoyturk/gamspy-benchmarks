from string import ascii_uppercase

import gamspy as gp
import pytest

from common.reference import Published
from miplib.letters_at_fixed_distance.gamspy_model import build_model, solve


@pytest.mark.parametrize(
    ("letters", "length"),
    [
        (3, 6),  # CABACB in the source
        (5, 11),  # ADAEC-DBCEB in the source
        (26, 53),
    ],
)
def test_letters(letters: int, length: int):
    string = solve(letters)
    reference = Published(length, "[2] in the README", integer=True)
    assert reference.matches(len(string))
    for number, letter in enumerate(ascii_uppercase[:letters], start=1):
        assert string.count(letter) == 2
        assert string.rindex(letter) - string.index(letter) == number + 1
    assert string.count("-") == length - 2 * letters


def test_no_solution():
    """MIPLIB 2017 lists `ponderthis0517-inf` as infeasible."""
    model = build_model(letters=26, length=52)
    model.solve(solver="CPLEX")
    assert model.status == gp.ModelStatus.IntegerInfeasible
