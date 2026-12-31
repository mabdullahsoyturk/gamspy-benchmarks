import gamspy as gp
import numpy as np
import pandas as pd
import pytest

from common.reference import Published
from minlplib.maximum_cut.data_loader import Data, find_squares, load
from minlplib.maximum_cut.gamspy_model import OPTIONS, build_model

SWAP = {"first": "second", "second": "first"}


@pytest.mark.parametrize(
    ("name", "reference"),
    [
        ("t2g10_5555", 6049461),
        pytest.param("toroidal2g20_5555", 24838942, marks=pytest.mark.full_license),
    ],
)
def test_maximum_cut(name: str, reference: int):
    data = load(name)
    model = build_model(data)
    model.solve(options=OPTIONS)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    # The solver proves that nothing is better by 1 or more.
    assert model.objective_estimation < model.objective_value + 1
    published = Published(reference, "MINLPLib and Biq Mac library", integer=True)
    assert published.matches(model.objective_value)

    # Add up the edges between the two parts.
    values = model.container["part"].toDict()
    part = {int(node): round(value) for node, value in values.items()}
    edges = data.edges
    cut = edges["first"].map(part) != edges["second"].map(part)
    assert edges["weight"][cut].sum() == reference


def test_squares():
    """Each edge of a grid is in two squares, or in four of them in three dimensions."""
    for name, squares in (("t2g10_5555", 2), ("toroidal3g7_6666", 4)):
        data = load(name)
        edges = [edge for _, edge in data.squares]
        assert len(edges) == squares * len(data.edges)
        assert all(edges.count(edge) == squares for edge in data.edges.index[:20])


def test_negative_edges():
    """Only one of the three edges is worth cutting, but each cut has two of them."""
    edges = pd.DataFrame(
        {"first": [1, 1, 2], "second": [2, 3, 3], "weight": [5, -1, -1]},
        index=["edge-1", "edge-2", "edge-3"],
    )
    for turn in range(3):
        # Each edge gets the large weight once, so each constraint matters.
        weights = edges.assign(weight=np.roll(edges["weight"], turn))
        for data in (weights, weights.rename(columns=SWAP)):
            model = build_model(Data(data, find_squares(data)))
            model.solve(options=OPTIONS)
            assert model.objective_value == pytest.approx(4)
