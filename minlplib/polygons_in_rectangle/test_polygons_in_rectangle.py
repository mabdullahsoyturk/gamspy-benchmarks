from itertools import combinations

import numpy as np
import pytest

from common.reference import Published
from minlplib.polygons_in_rectangle.data_loader import Data, load, move_to_middle
from minlplib.polygons_in_rectangle.gamspy_model import solve


def rotate_and_move(data: Data, model) -> list[tuple[np.ndarray, float]]:
    """Return the corners and the radius of each object."""
    m = model.container
    places = m["place"].toDense()
    angles = np.arctan2(m["sine"].toDense(), m["cosine"].toDense())
    objects = [([(0, 0)], radius) for radius in data.radii]
    objects += [(move_to_middle(polygon), 0) for polygon in data.polygons]
    result = []
    for (corners, radius), place, angle in zip(objects, places, angles, strict=True):
        cosine, sine = np.cos(angle), np.sin(angle)
        turn = np.array([[cosine, -sine], [sine, cosine]])
        result.append((np.array(corners, dtype=float) @ turn.T + place, radius))
    return result


def compute_gap(first: tuple, second: tuple) -> float:
    """Return the distance of two objects, or the negative overlap of two polygons."""
    (one, radius), (two, other_radius) = first, second
    if radius and other_radius:
        return np.linalg.norm(one[0] - two[0]) - radius - other_radius
    if radius:
        # Distance of the center from each edge of the polygon
        start, edge = two, np.roll(two, -1, axis=0) - two
        share = ((one[0] - start) * edge).sum(axis=1) / (edge**2).sum(axis=1)
        nearest = start + share.clip(0, 1)[:, None] * edge
        side = edge[:, 0] * (one[0] - start)[:, 1] - edge[:, 1] * (one[0] - start)[:, 0]
        inside = (side < 0).all() or (side > 0).all()
        assert not inside
        return np.linalg.norm(one[0] - nearest, axis=1).min() - radius
    # Two convex polygons are apart if they are apart across one of their edges.
    gaps = []
    for polygon in (one, two):
        edge = np.roll(polygon, -1, axis=0) - polygon
        normals = np.stack([edge[:, 1], -edge[:, 0]], axis=1)
        normals /= np.linalg.norm(normals, axis=1, keepdims=True)
        for normal in normals:
            a, b = one @ normal, two @ normal
            gaps += [a.min() - b.max(), b.min() - a.max()]
    return max(gaps)


def check(data: Data, model) -> None:
    sides = model.container["side"].toDense()
    assert (sides <= np.array(data.plate) + 1e-6).all()
    objects = rotate_and_move(data, model)
    for corners, radius in objects:
        assert (corners - radius >= -1e-6).all()
        assert (corners + radius <= sides + 1e-6).all()
    for first, second in combinations(objects, 2):
        if second[1] and not first[1]:
            first, second = second, first
        assert compute_gap(first, second) >= -1e-6
    assert sides.prod() - data.area == pytest.approx(model.objective_value)


@pytest.mark.parametrize(
    ("name", "waste"),
    [
        ("kall_circlespolygons_c1p11", 0.199602),
        ("kall_circlespolygons_c1p12", 0.339602),
        ("kall_circlesrectangles_c1r13", 0.214602),
    ],
)
def test_published(name: str, waste: float):
    data = load(name)
    model = solve(data, target=waste * (1 + 1e-5))
    assert Published(waste, f"MINLPLib, {name}").matches(model.objective_value)
    check(data, model)


def test_better_than_published():
    """The paper has 3.6296 for this instance."""
    data = load("kall_circlespolygons_c3p1b")
    waste = 3.613159
    model = solve(data, target=waste * (1 + 1e-5))
    assert model.objective_value <= waste * (1 + 1e-4)
    check(data, model)


def test_many_polygons():
    """Five polygons and a circle don't overlap. The best waste takes much longer."""
    data = load("kall_circlespolygons_c1p5b")
    model = solve(data, target=6)
    assert model.objective_value <= 6
    check(data, model)
