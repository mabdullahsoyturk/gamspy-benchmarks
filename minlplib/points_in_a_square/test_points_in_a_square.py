import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from minlplib.points_in_a_square.data_loader import load
from minlplib.points_in_a_square.gamspy_model import STARTS, build_model, choose_starts

OPTIMAL = (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("pointpack02", 2),
        ("pointpack04", 1),
        ("pointpack06", 0.3611111113),
        ("pointpack08", 0.2679491924),
        ("pointpack10", 0.1774764542),
        ("pointpack12", 0.1511110479),
        ("maxmin", 0.3660960077**2),
        ("pointpack14", 0.1217416185),
    ],
)
def test_points_in_a_square(name: str, value: float):
    # Many starts end in worse arrangements. Stop at the first one that doesn't.
    points = load(name)
    reference = Published(value, f"MINLPLib, {name}")
    for start in choose_starts(points, STARTS):
        model = build_model(points, start)
        model.solve()
        if model.status in OPTIMAL and reference.matches(model.objective_value):
            break
    assert model.status in OPTIMAL
    assert reference.matches(model.objective_value)

    # Check the distances and the square.
    position = model.container["position"].toDense()
    assert position.min() >= -1e-9
    assert position.max() <= 1 + 1e-9
    distances = np.linalg.norm(position[:, None] - position[None], axis=2)
    np.fill_diagonal(distances, np.inf)
    assert distances.min() ** 2 == pytest.approx(model.objective_value)
