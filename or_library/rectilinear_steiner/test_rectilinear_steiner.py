from itertools import combinations

import gamspy as gp
import numpy as np
import pandas as pd
import pytest

from common.reference import Proven, Published
from or_library.rectilinear_steiner.data_loader import Data, build_grid, load
from or_library.rectilinear_steiner.gamspy_model import build_model, get_pieces

LARGE = [pytest.mark.download, pytest.mark.full_license]


def check_network(data: Data, pieces: list[tuple[int, int]]) -> float:
    """Check that the pieces connect all points, and return their total length."""
    spots = {k: (x, y) for k, x, y in data.corners.itertuples(index=False)}
    lines = [(spots[start], spots[end]) for start, end in pieces]
    # All lines are horizontal or vertical.
    assert all(a[0] == b[0] or a[1] == b[1] for a, b in lines)
    points = list(data.points[["x", "y"]].itertuples(index=False, name=None))
    seen, waiting = set(), [points[0]]
    while waiting:
        spot = waiting.pop()
        if spot not in seen:
            seen.add(spot)
            waiting += [b for a, b in lines if a == spot]
            waiting += [a for a, b in lines if b == spot]
    assert seen >= set(points)
    return sum(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in lines)


def find_shortest(points: pd.DataFrame) -> float:
    """Return the length of the shortest network, without the model.

    It adds every possible set of new points at the corners of the grid, and connects
    all points with the shortest tree.
    """
    given = set(points[["x", "y"]].itertuples(index=False, name=None))
    corners = {(x, y) for x in points["x"] for y in points["y"]} - given
    # With n given points, the best network needs at most n - 2 new points.
    return min(
        measure_tree([*given, *new])
        for count in range(max(len(given) - 1, 1))
        for new in combinations(sorted(corners), count)
    )


def measure_tree(spots: list[tuple[float, float]]) -> float:
    """Return the length of the shortest tree without new points."""
    place = np.array(spots)
    distance = np.abs(place[:, None] - place[None]).sum(axis=2)
    nearest, total = distance[0].copy(), 0.0
    left = set(range(1, len(spots)))
    while left:
        point = min(left, key=nearest.__getitem__)
        total += nearest[point]
        left.remove(point)
        nearest = np.minimum(nearest, distance[point])
    return total


def make_random(seed: int, size: int) -> pd.DataFrame:
    """Return whole coordinates, so that points often share a line."""
    spots = np.random.default_rng(seed).integers(0, 12, (size, 2)).astype(float)
    return pd.DataFrame(
        {"point": range(1, size + 1), "x": spots[:, 0], "y": spots[:, 1]}
    )


def solve(model: gp.Model) -> float:
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def test_parser():
    data = load("estein1-1")
    assert data.points.to_numpy().tolist() == [
        [1, 0.7, 0.96],
        [2, 0.88, 0.46],
        [3, 0.88, 0.16],
        [4, 0.19, 0.26],
        [5, 0.19, 0.06],
    ]


def test_grid():
    points = pd.DataFrame({"point": [1, 2, 3], "x": [0, 2, 5], "y": [0, 1, 1]})
    data = build_grid(points)
    assert data.corners.to_numpy().tolist() == [
        [1, 0, 0],
        [2, 2, 0],
        [3, 5, 0],
        [4, 0, 1],
        [5, 2, 1],
        [6, 5, 1],
    ]
    one_way = [
        [1, 2, 2],
        [2, 3, 3],
        [4, 5, 2],
        [5, 6, 3],
        [1, 4, 1],
        [2, 5, 1],
        [3, 6, 1],
    ]
    other_way = [[end, start, length] for start, end, length in one_way]
    assert sorted(data.pieces.to_numpy().tolist()) == sorted(one_way + other_way)
    assert data.terminals == [1, 5, 6]


@pytest.mark.parametrize("name", ["estein1", "estein1-0", "estein1-47", "estein1-x"])
def test_wrong_name(name):
    with pytest.raises(ValueError, match="estein1"):
        load(name)


@pytest.mark.parametrize("seed", [2, 3, 1002, 1003])
def test_random_problems(seed):
    points = make_random(seed, 5)
    data = build_grid(points)
    model = build_model(data)
    shortest = find_shortest(points)
    assert solve(model) == pytest.approx(shortest)
    assert check_network(data, get_pieces(model)) == pytest.approx(shortest)


def test_proven():
    data = load("estein1-9")
    model = build_model(data)
    reference = Proven(1.64, "our own solve and a method that tries all new points")
    assert reference.matches(find_shortest(data.points))
    assert reference.matches(solve(model))
    assert reference.matches(check_network(data, get_pieces(model)))


# SteinLib multiplies all coordinates by 10,000,000.
@pytest.mark.parametrize(
    ("name", "value"),
    [
        pytest.param("estein10-1", 22920745, marks=LARGE),
        pytest.param("estein10-2", 19134104, marks=LARGE),
        pytest.param("estein20-1", 33703886, marks=LARGE),
    ],
)
def test_published(name, value):
    data = load(name)
    model = build_model(data)
    reference = Published(
        value, "SteinLib, test sets ES10FST and ES20FST", integer=True
    )
    assert reference.matches(solve(model) * 10**7)
    assert reference.matches(check_network(data, get_pieces(model)) * 10**7)
