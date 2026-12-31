from itertools import combinations
from math import dist

import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from minlplib.tsp_with_neighborhoods.data_loader import load
from minlplib.tsp_with_neighborhoods.gamspy_model import (
    build_model,
    find_tours,
    solve,
)

LENGTHS = {
    "tspn05": 191.255,
    "tspn08": 290.567,
    "tspn10": 225.126,
    "tspn12": 265.858,
    "tspn15": 334.292,
}
# The better solutions of MINLPLib, and the subtour constraints in its instances
RELAXED = {
    "tspn12": (262.6473957, [[1, 3, 4, 11], [1, 3, 4]]),
    "tspn15": (
        327.1390621,
        [
            [1, 6, 8, 10, 15],
            [1, 8, 10, 15],
            [1, 2, 4, 5, 6, 7, 8, 9, 10, 12, 14, 15],
            [1, 4, 5, 6, 7, 8, 9, 10, 12, 15],
        ],
    ),
}


@pytest.mark.parametrize(("name", "reference"), LENGTHS.items())
def test_tsp_with_neighborhoods(name: str, reference: float):
    ellipses = load(name)
    model = build_model(ellipses)
    tour = solve(model)
    assert model.status == gp.ModelStatus.OptimalGlobal
    source = f"Gentilini, minlp.org, table 1, {name}"
    assert Published(reference, source).matches(model.objective_value)
    assert model.objective_value == pytest.approx(reference, abs=6e-4)

    assert sorted(map(int, tour)) == list(ellipses.index)
    values = model.container["point"].toDict()
    points = {place: (values[place, "x"], values[place, "y"]) for place in tour}
    for place, (x, y) in points.items():
        row = ellipses.loc[int(place)]
        across = (x - row["center_x"]) / row["radius_x"]
        along = (y - row["center_y"]) / row["radius_y"]
        assert across**2 + along**2 <= 1 + 1e-4
    ways = zip(tour, tour[1:] + tour[:1], strict=True)
    length = sum(dist(points[first], points[second]) for first, second in ways)
    assert length == pytest.approx(model.objective_value, abs=1e-3)


@pytest.mark.parametrize("name", RELAXED)
def test_minlplib(name: str):
    # MINLPLib has only a few subtour constraints. Its best solution has subtours.
    reference, subtours = RELAXED[name]
    model = build_model(load(name))
    m = model.container
    m["subtour"].setRecords(range(len(subtours)))
    m["inside"].setRecords(
        [(count, place) for count, places in enumerate(subtours) for place in places]
    )
    options = gp.Options(relative_optimality_gap=0, threads=4)
    model.solve(solver="CPLEX", options=options)
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert Published(reference, f"MINLPLib, {name}").matches(model.objective_value)
    assert model.objective_value == pytest.approx(reference, abs=1e-4)
    assert len(find_tours(model)) > 1


def test_bounds():
    # Compare the bounds with the distances of many points on both ellipses.
    ellipses = load("tspn15")
    m = build_model(ellipses).container
    shortest, longest = m["shortest"].toDict(), m["longest"].toDict()
    angles = np.linspace(0, 2 * np.pi, 73)
    circle = np.column_stack([np.cos(angles), np.sin(angles)])
    points = {
        place: row[["center_x", "center_y"]].to_numpy()
        + circle * row[["radius_x", "radius_y"]].to_numpy()
        for place, row in ellipses.iterrows()
    }
    for first, second in combinations(points, 2):
        ways = points[first][:, None] - points[second][None, :]
        distances = np.hypot(ways[..., 0], ways[..., 1])
        pair = str(first), str(second)
        assert shortest.get(pair, 0) <= distances.min() + 1e-9
        assert longest[pair] >= distances.max() - 1e-9


@pytest.mark.parametrize(
    ("name", "sums"),
    [
        ("tspn05", [417, 376, 28, 30]),
        ("tspn08", [317, 511.5, 65, 62.5]),
        ("tspn10", [829, 557, 62, 66]),
        ("tspn12", [723, 647.5, 94, 80.5]),
        ("tspn15", [805, 872, 67, 66]),
    ],
)
def test_data(name: str, sums: list[float]):
    ellipses = load(name)
    assert list(ellipses.index) == list(range(1, int(name[4:]) + 1))
    columns = ["center_x", "center_y", "radius_x", "radius_y"]
    assert ellipses[columns].sum().to_list() == pytest.approx(sums)
