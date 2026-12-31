from itertools import combinations, product

import gamspy as gp
import pytest

from common.reference import Published
from minlplib.constrained_layout.data_loader import load
from minlplib.constrained_layout.gamspy_model import OPTIONS, build_model


@pytest.mark.parametrize(
    ("name", "reference"),
    [
        ("clay0203", 41573.26241),
        ("clay0204", 6545),
        ("clay0205", 8092.5),
        ("clay0303", 26669.1096),
        ("clay0304", 40262.3875),
        ("clay0305", 8092.5),
    ],
)
def test_constrained_layout(name: str, reference: float):
    data = load(name)
    model = build_model(data)
    model.solve(solver="CPLEX", options=OPTIONS)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert Published(reference, f"MINLPLib, {name}m").matches(model.objective_value)

    place = model.container["place"].toDict()
    size = data.rectangles
    # All corners of a rectangle are in the same circle.
    for rectangle, (width, height) in size.iterrows():
        corners = [
            (
                place[rectangle, "x"] + right * width / 2,
                place[rectangle, "y"] + upper * height / 2,
            )
            for right, upper in product((-1, 1), repeat=2)
        ]
        assert any(
            all(
                (x - circle.x) ** 2 + (y - circle.y) ** 2 <= circle.radius**2 + 1e-4
                for x, y in corners
            )
            for circle in data.circles.itertuples()
        )
    # The rectangles don't overlap by more than the solver's tolerances allow.
    for one, other in combinations(size.index, 2):
        gaps = [
            abs(place[one, d] - place[other, d])
            - (size.loc[one, d] + size.loc[other, d]) / 2
            for d in ("x", "y")
        ]
        assert max(gaps) >= -1e-4
    cost = sum(
        weight * abs(place[str(first), d] - place[str(second), d])
        for first, second, weight in data.weights.itertuples(index=False)
        for d in ("x", "y")
    )
    assert cost == pytest.approx(model.objective_value, rel=1e-5)
