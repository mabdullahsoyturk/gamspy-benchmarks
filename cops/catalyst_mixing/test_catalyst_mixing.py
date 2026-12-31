import math

import gamspy as gp
import pytest

from common.reference import Published
from cops.catalyst_mixing.data_loader import load
from cops.catalyst_mixing.gamspy_model import build_model

REPORT = "COPS 3.0, Table 14.2, https://www.mcs.anl.gov/~more/cops/cops3.pdf"


def find_optimum() -> tuple[float, float, float, float]:
    """Return the exact optimum, the best mix in the middle part, and where it is used.

    The best policy has three parts: only the first catalyst, then a constant mix, then
    only the second catalyst. The conditions for an optimal control (Pontryagin's
    principle) give the ratio r of the middle substance to the raw material in the
    middle part, and everything else follows from it with formulas.
    """
    low, high = 0.0, 0.1
    for _ in range(100):
        r = (low + high) / 2
        if r**2 * (11 - 100 * r) < (1 - 10 * r) ** 2 * (1 - 9 * r) * (1 + r):
            low = r
        else:
            high = r
    # This mix keeps the ratio constant.
    odds = r / ((1 - 10 * r) * (1 + r))
    mix = odds / (1 + odds)
    # The middle substance has this share of both. It grows from 0 to it at first.
    share = r / (1 + r)
    first = -math.log(1 - 11 * share) / 11
    # In the last part, the middle substance shrinks by this factor.
    factor = (1 - 10 * r) / (1 - 9 * r)
    last = 1 + math.log(factor)
    both = math.exp(-(1 - mix) * share * (last - first))
    return both * (1 - share + share * factor) - 1, mix, first, last


@pytest.mark.parametrize(
    "intervals", [80, pytest.param(100, marks=pytest.mark.full_license)]
)
def test_catalyst_mixing(intervals):
    model = build_model(load(intervals))
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(-0.0480556, REPORT).matches(model.objective_value)

    optimum, best_mix, first, last = find_optimum()
    assert model.objective_value == pytest.approx(optimum, rel=1e-5)
    mix = model.container["mix"].toDense().mean(axis=1)
    before, after = int(first * intervals), math.ceil(last * intervals)
    assert mix[:before] == pytest.approx(1, abs=1e-6)
    assert mix[after:intervals] == pytest.approx(0, abs=1e-6)
    # Inside the middle part, the mix of single intervals hardly matters.
    assert mix[before + 1 : after - 1].mean() == pytest.approx(best_mix, abs=0.01)
