from dataclasses import replace
from itertools import product

import gamspy as gp
import pytest

from common.reference import Proven, Published
from miplib.contiguous_bin_packing.data_loader import Data, load
from miplib.contiguous_bin_packing.gamspy_model import build_model, solve


def compute_height(data: Data, starts: list[int]) -> int:
    columns = [0] * data.width
    for (width, height), start in zip(data.items, starts, strict=True):
        assert 1 <= start <= data.width - width + 1
        for column in range(start - 1, start - 1 + width):
            columns[column] += height
    return max(columns)


def check(data: Data, reference: Proven | Published):
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1 + 1e-6
    assert reference.matches(model.objective_value)

    start = model.container["start"].toDense()
    assert (start.round().sum(axis=1) == 1).all()
    starts = (start.argmax(axis=1) + 1).tolist()
    assert compute_height(data, starts) == round(model.objective_value)


@pytest.mark.parametrize(
    ("width", "items"),
    [
        (4, [(3, 2), (2, 3), (3, 4), (1, 5), (2, 1)]),
        (5, [(2, 7), (3, 3), (4, 2), (2, 2), (1, 6), (5, 1)]),
        (6, [(4, 3), (4, 4), (2, 5), (3, 1), (1, 9)]),
        # An item is as wide as the strip.
        (3, [(3, 2), (2, 2), (2, 3), (1, 4)]),
    ],
)
def test_all_places(width: int, items: list[tuple[int, int]]):
    data = Data(width, items)
    all_places = product(*(range(1, width - item[0] + 2) for item in items))
    best = min(compute_height(data, places) for places in all_places)
    check(data, Proven(best, "all places", integer=True))


@pytest.mark.download
def test_default_instance():
    check(load(), Proven(70, "CPLEX", integer=True))


@pytest.mark.download
def test_bppc8_09():
    # MIPLIB has this instance without the two widest items.
    data = load("cl_08_020_09")
    items = [item for item in data.items if item[0] < 97]
    assert len(items) == len(data.items) - 2
    check(replace(data, items=items), Published(472, "MIPLIB 2017", integer=True))


@pytest.mark.download
def test_data():
    data = load("cl_04_020_08")
    assert data.width == 100
    assert len(data.items) == 20
    assert data.items[:3] == [(30, 15), (13, 3), (7, 27)]
