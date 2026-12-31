from collections import Counter
from itertools import combinations
from math import dist, hypot

import numpy as np
import pytest

from common.reference import Proven, Published
from minlplib.recursive_circle_packing.data_loader import Data, load
from minlplib.recursive_circle_packing.gamspy_model import (
    Packing,
    find_places,
    get_lower_bound,
    solve,
)


def check(data: Data, packing: Packing) -> int:
    """Check the packing with the radii of the rings, and count the rectangles."""
    packed = Counter()
    for container, rings in packing.contents.items():
        packed.update(rings)
        outer = data.types["outer"][rings]
        places = packing.places[container]
        assert len(places) == len(rings)
        for one, two in combinations(range(len(rings)), 2):
            distance = dist(places[one], places[two])
            assert distance >= outer.iloc[one] + outer.iloc[two] - 1e-5
        kind = packing.containers["kind"][container]
        for (x, y), radius in zip(places, outer, strict=True):
            if kind == "rectangle":
                assert abs(x) + radius <= data.width / 2 + 1e-5
                assert abs(y) + radius <= data.height / 2 + 1e-5
            else:
                assert hypot(x, y) + radius <= data.types["inner"][kind] + 1e-5
    assert packed == data.types["count"].to_dict()

    # There aren't more rings with contents than rings of this type.
    used = packing.containers["kind"][list(packing.contents)].value_counts()
    rectangles = used.pop("rectangle")
    assert (used <= data.types["count"][used.index]).all()
    return rectangles


@pytest.mark.parametrize(
    ("name", "reference"),
    [
        ("example", Proven(1, "lower bound", integer=True)),
        pytest.param(
            "s05i1",
            Published(1, "[2] in the README, table 4", integer=True),
            marks=pytest.mark.download,
        ),
    ],
)
def test_optimal_packing(name: str, reference: Proven | Published):
    data = load(name)
    rectangles = check(data, solve(data))
    # The rings don't fit into less, so this is optimal.
    assert rectangles == get_lower_bound(data)
    assert reference.matches(rectangles)


@pytest.mark.parametrize(
    ("kind", "rings", "fit"),
    [
        # Seven rings need three times their radius, which is 2.1. There is 1.9.
        ("type-1", ["type-3"] * 7, False),
        # Four rings need 1 + sqrt(2) times their radius, which is 1.69.
        ("type-1", ["type-3"] * 4, True),
        # Two rings need the sum of their radii, which is 2.05.
        ("type-1", ["type-2", "type-3"], False),
        ("type-2", ["type-3"], True),
        # Next to each other, two rings need 8.4 and three rings 12.6. There is 10.
        ("rectangle", ["type-1"] * 4, True),
        ("rectangle", ["type-1"] * 9, False),
    ],
)
def test_places(kind: str, rings: list[str], fit: bool):
    places = find_places(load("example"), kind, rings, np.random.default_rng(1))
    assert (places is not None) == fit
