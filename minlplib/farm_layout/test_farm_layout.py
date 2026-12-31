from itertools import combinations

import gamspy as gp
import pytest

from common.reference import Published
from minlplib.farm_layout.data_loader import load
from minlplib.farm_layout.gamspy_model import OPTIONS, build_model


@pytest.mark.parametrize(
    ("name", "reference"),
    [
        ("flay02", 37.94733193),
        ("flay03", 48.98979486),
        ("flay04", 54.40588235),
        ("flay05", 64.49806198),
        ("flay06", 66.93280212),
    ],
)
def test_farm_layout(name: str, reference: float):
    data = load(name)
    model = build_model(data)
    model.solve(solver="CPLEX", options=OPTIONS)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert Published(reference, f"MINLPLib, {name}m").matches(model.objective_value)

    # Measure the farm and check that the fields are large enough and don't overlap.
    m = model.container
    start, side = m["start"].toDict(), m["side"].toDict()
    boxes = [
        [(start[field, d], start[field, d] + side[field, d]) for d in ("x", "y")]
        for field in m["i"].toList()
    ]
    length, width = (max(box[d][1] for box in boxes) for d in (0, 1))
    assert 2 * (length + width) <= model.objective_value + 1e-5
    for area, ((left, right), (low, high)) in zip(data.areas, boxes, strict=True):
        assert min(left, low) >= -1e-6
        assert (right - left) * (high - low) >= area * (1 - 1e-5)
    for one, other in combinations(boxes, 2):
        gaps = [max(one[d][0] - other[d][1], other[d][0] - one[d][1]) for d in (0, 1)]
        assert max(gaps) >= -1e-5
