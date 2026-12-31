import gamspy as gp
import numpy as np
import pandas as pd
import pytest

from common.reference import Published
from or_library.euclidean_steiner.data_loader import Data, load, parse
from or_library.euclidean_steiner.gamspy_model import build_model, get_network

# With three or four points, some equations are empty.
pytestmark = pytest.mark.filterwarnings(
    "ignore::gamspy.exceptions.EmptyEquationWarning"
)


def check_network(data: Data, places: pd.DataFrame, links: list) -> float:
    """Check that the links connect all points, and return their total length."""
    spots = {
        f"i{p}": np.array([x, y]) for p, x, y in data.points.itertuples(index=False)
    }
    spots |= {p: np.array([x, y]) for p, x, y in places.itertuples(index=False)}
    # A connected network with one link less than points is a tree.
    assert len(links) == len(spots) - 1
    seen, waiting = set(), ["i1"]
    while waiting:
        point = waiting.pop()
        if point not in seen:
            seen.add(point)
            waiting += [b for a, b in links if a == point]
            waiting += [a for a, b in links if b == point]
    assert seen == set(spots)
    return sum(float(np.linalg.norm(spots[a] - spots[b])) for a, b in links)


def find_shortest(data: Data) -> float:
    """Return the length of the shortest network, without the model.

    It tries every tree in which each new point has three links, and moves the new
    points until the length stops falling. For a fixed tree, this finds the optimum.
    """
    spots = data.points[["x", "y"]].to_numpy()
    size = len(spots)

    def grow(links: list[tuple[int, int]], point: int) -> list[list[tuple[int, int]]]:
        """Add the given points one after another, each in the middle of a link."""
        if point == size:
            return [links]
        new = size + point - 2
        return [
            tree
            for k, (a, b) in enumerate(links)
            for tree in grow(
                [*links[:k], *links[k + 1 :], (a, new), (b, new), (point, new)],
                point + 1,
            )
        ]

    trees = np.array(grow([(0, size), (1, size), (2, size)], 3))
    return shorten(spots, trees).min()


def shorten(spots: np.ndarray, trees: np.ndarray) -> np.ndarray:
    """Return the shortest length of each tree.

    Each step moves all new points to a weighted average of their neighbors.
    """
    size, new = len(spots), len(spots) - 2
    start, end = trees[:, :, 0], trees[:, :, 1]
    row = np.arange(len(trees))[:, None]
    places = np.tile(np.vstack([spots, spots[:new]]), (len(trees), 1, 1))
    places[:, size:] = spots.mean(axis=0)
    places[:, size:] += np.random.default_rng(1).normal(0, 1e-3, (new, 2))
    for _ in range(2000):
        gaps = np.linalg.norm(places[row, start] - places[row, end], axis=2)
        weights = 1 / np.sqrt(gaps**2 + 1e-14)
        matrix = np.zeros((len(trees), size + new, size + new))
        matrix[row, start, end] = matrix[row, end, start] = -weights
        diagonal = np.arange(size + new)
        matrix[:, diagonal, diagonal] = -matrix.sum(axis=2)
        places[:, size:] = np.linalg.solve(
            matrix[:, size:, size:], -matrix[:, size:, :size] @ spots
        )
    return np.linalg.norm(places[row, start] - places[row, end], axis=2).sum(axis=1)


def make_random(seed: int, size: int) -> Data:
    random = np.random.default_rng(seed)
    spots = random.integers(0, 20, (size, 2)) / 20
    return Data(
        pd.DataFrame({"point": range(1, size + 1), "x": spots[:, 0], "y": spots[:, 1]})
    )


def solve(model: gp.Model) -> float:
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def test_parser():
    points = load("estein1-1").points
    assert points.to_numpy().tolist() == [
        [1, 0.7, 0.96],
        [2, 0.88, 0.46],
        [3, 0.88, 0.16],
        [4, 0.19, 0.26],
        [5, 0.19, 0.06],
    ]
    assert len(load("estein1-18").points) == 62
    # The note in the file is about this point.
    assert load("estein1-31").points.loc[4, ["x", "y"]].tolist() == [0.32, 0.14]


@pytest.mark.parametrize(
    ("text", "message"),
    [("1 3 0 0 1 0 1", "fewer points"), ("1 3 0 0 1 0 1 1 5", "more numbers")],
)
def test_wrong_file(text, message):
    (data,) = parse("1 3 0 0 1 0 1 1")
    assert data.points.to_numpy().tolist() == [[1, 0, 0], [2, 1, 0], [3, 1, 1]]
    with pytest.raises(ValueError, match=message):
        parse(text)


@pytest.mark.parametrize("name", ["estein1", "estein1-0", "estein1-47", "estein1-x"])
def test_wrong_name(name):
    with pytest.raises(ValueError, match="estein1"):
        load(name)


def test_square():
    # The best network for a square has two new points and the length 1 + sqrt(3).
    points = pd.DataFrame({"point": [1, 2, 3, 4], "x": [0, 1, 1, 0], "y": [0, 0, 1, 1]})
    model = build_model(Data(points.astype({"x": float, "y": float})))
    assert solve(model) == pytest.approx(1 + np.sqrt(3), rel=1e-5)


def test_flat_problem():
    # The points are far apart in only one direction. So the limits for links that
    # don't exist must be large enough for x and y.
    x, y = [0, 0, 0.33, 0.66, 1, 1], [0, 0.1, 0, 0.1, 0, 0.1]
    data = Data(pd.DataFrame({"point": range(1, 7), "x": x, "y": y}))
    assert find_shortest(data) == pytest.approx(1.193934, rel=1e-5)
    assert solve(build_model(data)) == pytest.approx(1.193934, rel=1e-5)


@pytest.mark.parametrize(("seed", "size"), [(1, 3), (2, 5), (3, 5), (4, 6)])
def test_random_problems(seed, size):
    data = make_random(seed, size)
    model = build_model(data)
    shortest = find_shortest(data)
    assert solve(model) == pytest.approx(shortest, rel=1e-5)
    assert check_network(data, *get_network(model)) == pytest.approx(shortest, rel=1e-5)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("estein1-1", 1.664399322),
        ("estein1-9", 1.559422863),
        ("estein1-4", 2.138789039),
    ],
)
def test_published(name, value):
    data = load(name)
    model = build_model(data)
    reference = Published(value, "OR-Library, estein1opt.txt")
    assert reference.matches(solve(model))
    assert reference.matches(check_network(data, *get_network(model)))
