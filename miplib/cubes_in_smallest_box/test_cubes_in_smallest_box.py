from itertools import combinations

import gamspy as gp
import pytest

from common.reference import Proven, Published
from miplib.cubes_in_smallest_box.gamspy_model import build_model, solve


@pytest.mark.parametrize(
    ("largest", "reference"),
    [
        # The cubes 2 and 3 need a side of 5, and the other two sides are at least 3.
        (3, Proven(11, "the two largest cubes", integer=True)),
        (5, Published(21, "MIPLIB 2017, neos-5149806-wieprz", integer=True)),
        (6, Proven(26, "CPLEX", integer=True)),
    ],
)
def test_cubes(largest: int, reference: Proven | Published):
    model = build_model(largest)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1
    assert reference.matches(model.objective_value)

    m = model.container
    box, start = m["box"].toDense(), m["start"].toDense()
    assert box.sum() == pytest.approx(reference.value)
    for side, place in enumerate(start, start=1):
        assert (place >= -1e-6).all()
        assert (place + side <= box + 1e-6).all()
    for one, two in combinations(range(largest), 2):
        # In one direction, a cube ends before the other one starts.
        gap = abs(start[one] + (one + 1) / 2 - start[two] - (two + 1) / 2)
        assert (gap >= (one + 1) / 2 + (two + 1) / 2 - 1e-6).any()
