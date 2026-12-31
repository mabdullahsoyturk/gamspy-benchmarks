from collections import Counter
from itertools import combinations

import gamspy as gp
import pytest

from common.reference import Proven, Published
from or_library.strip_packing.data_loader import Data, load, load_file, make_data
from or_library.strip_packing.gamspy_model import build_model, get_places

OPTIMAL_HEIGHT = "optimal height in table 1 of strip1.txt"


def solve(data: Data) -> gp.Model:
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    return model


def check_packing(data: Data, model: gp.Model) -> None:
    """Check in plain Python that the packing is right and has the reported height."""
    shapes = data.shapes.set_index("shape")
    places = get_places(model)
    packed = Counter(shapes.loc[shape, "item"] for shape, _, _ in places)
    assert packed == dict(zip(data.items["item"], data.items["count"], strict=True))

    rectangles = [
        (x, x + shapes.loc[shape, "width"], y, y + shapes.loc[shape, "height"])
        for shape, x, y in places
    ]
    assert all(right <= data.strip_width for _, right, _, _ in rectangles)
    assert max(top for _, _, _, top in rectangles) == round(model.objective_value)
    for a, b in combinations(rectangles, 2):
        assert a[1] <= b[0] or b[1] <= a[0] or a[3] <= b[2] or b[3] <= a[2]


def test_parser():
    problems = load_file("strip1")
    assert len(problems) == 21
    counts = [data.items["count"].sum() for data in problems.values()]
    assert counts[::3] == [16, 25, 28, 49, 73, 97, 196]
    # The items of each problem fill the strip up to the optimal height.
    heights = [data.lowest_height for data in problems.values()]
    assert heights[::3] == [20, 15, 30, 60, 90, 120, 240]

    data = load("strip1-C1P1")
    assert data.strip_width == 20
    # The first item has height 2 and width 12. It can also be turned.
    assert data.shapes.iloc[0].tolist() == [1, 1, 2, 12]
    assert data.shapes.iloc[1].tolist() == [2, 1, 12, 2]


@pytest.mark.parametrize("name", ["strip1", "strip1-C1P4", "strip1-C8P1"])
def test_unknown_problem(name):
    with pytest.raises(ValueError, match="C1P1, C1P2"):
        load(name)


def test_small_problem():
    # The total area needs a height of 3, but the two squares can't lie side by side.
    data = make_data(strip_width=3, sizes=[(2, 2), (2, 2), (1, 1)])
    assert data.lowest_height == 3
    model = solve(data)
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert Proven(4, "two squares on top of each other", integer=True).matches(
        model.objective_value
    )
    check_packing(data, model)


@pytest.mark.full_license
@pytest.mark.parametrize("name", ["strip1-C1P1", "strip1-C1P2", "strip1-C1P3"])
def test_strip_packing(name):
    data = load(name)
    model = solve(data)
    assert model.status == gp.ModelStatus.OptimalGlobal
    reference = Published(20, OPTIMAL_HEIGHT, integer=True)
    assert reference.matches(model.objective_value)
    check_packing(data, model)
