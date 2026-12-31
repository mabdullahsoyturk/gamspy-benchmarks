import gamspy as gp
import pytest

from common.reference import Published
from minlplib.crossing_minimization.data_loader import load
from minlplib.crossing_minimization.gamspy_model import (
    OPTIONS,
    build_model,
    list_orders,
)


@pytest.mark.parametrize(
    ("name", "reference"),
    [
        ("edgecross10-010", 1),
        pytest.param("edgecross20-040", 57, marks=pytest.mark.full_license),
    ],
)
def test_crossing_minimization(name: str, reference: int):
    data = load(name)
    model = build_model(data)
    model.solve(solver="CPLEX", options=OPTIONS)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    # The solver proves that nothing is better by 1 or more.
    assert model.objective_estimation > model.objective_value - 1
    published = Published(reference, f"MINLPLib, {name}", integer=True)
    assert published.matches(model.objective_value)

    # Count the crossings in the drawing.
    orders = list_orders(model)
    nodes = list(range(1, data.nodes + 1))
    assert sorted(orders["top"]) == sorted(orders["bottom"]) == nodes
    ends = [
        (orders["top"].index(top), orders["bottom"].index(bottom))
        for top, bottom in data.edges
    ]
    crossings = sum(a < c and b > d for a, b in ends for c, d in ends)
    assert crossings == reference
