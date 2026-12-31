from dataclasses import replace
from itertools import product

import gamspy as gp
import numpy as np
import pytest

from common.reference import Proven, Published
from miplib.scoring_systems.data_loader import Data, load
from miplib.scoring_systems.gamspy_model import build_model, solve


def compute_objective(data: Data, points: np.ndarray, start: int) -> float:
    score = data.features.to_numpy() @ points + start
    # A score of 0 is always wrong.
    errors = (np.sign(score) != data.label).sum()
    used = np.count_nonzero(points)
    return errors + data.price * used + data.point_price * np.abs(points).sum()


def check(data: Data, reference: Proven | Published):
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    # The solver stops at a relative gap of 1e-6, and no value here is above 100.
    assert model.objective_estimation > model.objective_value - 1e-4
    assert reference.matches(model.objective_value)

    m = model.container
    points = m["points"].toDense().round().astype(int)
    start = round(m["start"].toValue())
    assert np.abs(points).max() <= data.max_points
    assert np.count_nonzero(points) <= data.max_features
    assert abs(start) <= data.max_start
    assert compute_objective(data, points, start) == pytest.approx(
        model.objective_value, abs=1e-6
    )


def test_scoring_systems():
    # The best scoring system has two features. The proof is faster with this limit.
    data = replace(load(), max_features=2)
    check(data, Published(35.76784210526315, "MIPLIB 2017"))


@pytest.mark.parametrize(
    ("names", "first", "largest", "price", "max_features"),
    [
        # The best points use both signs and as many features as they can.
        (["SingleEpithelialCellSize", "Mitoses", "UniformityOfCellShape"], *case)
        for case in [(311, 10, 0.1, 3), (311, 10, 0.1, 2), (311, 10, 0.1, 1)]
    ]
    + [
        # Many examples are equal here.
        (["ClumpThickness", "NormalNucleoli", "Mitoses"], 269, 5, price, 3)
        for price in (0.1, 3)
    ],
)
def test_all_points(
    names: list[str], first: int, largest: int, price: float, max_features: int
):
    """Compare with all points of three features and 80 examples."""
    data = load()
    features = data.features.iloc[first : first + 80][names]
    # With the opposite numbers in one column, one feature needs negative points.
    features = features.assign(**{names[1]: 11 - features[names[1]]})
    small = Data(
        features=features.clip(upper=largest),
        label=data.label.iloc[first : first + 80],
        price=price,
        max_features=max_features,
        max_points=2,
        max_start=30,
    )
    best = min(
        compute_objective(small, np.array(points), start)
        for points in product(range(-2, 3), repeat=3)
        if np.count_nonzero(points) <= max_features
        for start in range(-30, 31)
    )
    check(small, Proven(best, "all points"))


def test_kinds():
    regularized, best, limited = (
        load(f"breastcancer-{kind}")
        for kind in ("regularized", "best", "max_5_features")
    )
    assert regularized.price == pytest.approx(6.83)
    # Nine features cost less than one error.
    assert best.price == limited.price == pytest.approx(0.09)
    assert (regularized.max_features, best.max_features) == (9, 9)
    assert limited.max_features == 5
