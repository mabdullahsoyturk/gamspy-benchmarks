import math

import numpy as np
import pytest

from common.reference import Published
from minlplib.planar_graph_circle_packing.data_loader import Data, load
from minlplib.planar_graph_circle_packing.gamspy_model import (
    STARTS,
    choose_starts,
    draw_graph,
    solve,
)


def test_planar_graph_circle_packing():
    data = load()
    model = solve(data, choose_starts(data, STARTS))
    reference = Published(0, "MINLPLib, tricp")
    assert model.objective_value == pytest.approx(reference.value, abs=1e-6)

    # Two circles touch if they are neighbors, and lie apart otherwise.
    centers = model.container["x"].toDense()
    radius = model.container["r"].toDense()
    for i in data.nodes:
        for j in range(i + 1, len(data.nodes)):
            gap = math.dist(centers[i], centers[j]) - radius[i] - radius[j]
            if (i, j) in data.edges:
                assert gap == pytest.approx(0, abs=1e-5)
            else:
                assert gap > 1e-3

    assert radius == pytest.approx(_radii(data), abs=1e-5)


def _radii(data: Data) -> np.ndarray:
    """Find the radii without the positions, with Thurston's method.

    The neighbors of an inner circle go once around it, so the angles between them have
    to add up to a full circle. Circles with a smaller sum are too large.
    """
    neighbors = {node: set() for node in data.nodes}
    for i, j in data.edges:
        neighbors[i].add(j)
        neighbors[j].add(i)
    radius = np.ones(len(data.nodes))
    for i, (j, k) in ((0, (9, 19)), (9, (0, 19)), (19, (0, 9))):
        a, b, c = (data.corners[node] for node in (i, j, k))
        radius[i] = (math.dist(a, b) + math.dist(a, c) - math.dist(b, c)) / 2
    # Two neighbors that come one after the other form a triangle with the circle.
    drawing = draw_graph(data)
    triangles = {}
    for i in data.nodes:
        if i not in data.corners:
            circle = sorted(
                neighbors[i], key=lambda j: math.atan2(*(drawing[j] - drawing[i]))
            )
            triangles[i] = list(zip(circle, circle[1:] + circle[:1], strict=True))
    for _ in range(3000):
        for i, pairs in triangles.items():
            total = 0.0
            for j, k in pairs:
                a, b = radius[i] + radius[j], radius[i] + radius[k]
                c = radius[j] + radius[k]
                total += math.acos((a * a + b * b - c * c) / (2 * a * b))
            radius[i] *= total / (2 * math.pi)
    return radius
