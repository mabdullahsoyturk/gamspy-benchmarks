from itertools import permutations

import numpy as np
import pytest

from common.reference import Published
from minlplib.ellipsoids_in_box.data_loader import Data, load
from minlplib.ellipsoids_in_box.gamspy_model import solve


def check(data: Data, model) -> None:
    """Check many points on each ellipsoid."""
    small = 1e-6
    m = model.container
    sides, centers, axes = (m[n].toDense() for n in ("side", "center", "axis"))
    assert (sides <= np.array(data.box) + small).all()
    points = np.random.default_rng(1).normal(size=(50_000, 3))
    points /= np.linalg.norm(points, axis=1, keepdims=True)
    surfaces = []
    for radii, center, axis in zip(data.ellipsoids, centers, axes, strict=True):
        assert axis @ axis.T == pytest.approx(np.eye(3), abs=small)
        surface = points * radii @ axis + center
        assert (surface >= -small).all()
        assert (surface <= sides + small).all()
        surfaces.append(surface)
    # The points of one ellipsoid are outside of every other one.
    for first, second in permutations(range(len(surfaces)), 2):
        own = (surfaces[first] - centers[second]) @ axes[second].T
        assert ((own / data.ellipsoids[second]) ** 2).sum(axis=1).min() >= 1 - 1e-5
    assert sides.prod() == pytest.approx(model.objective_value)


@pytest.mark.parametrize(
    ("name", "volume"),
    [("kall_ellipsoids_tc02b", 32.4), ("kall_ellipsoids_tc03c", 35.64096)],
)
def test_published(name: str, volume: float):
    data = load(name)
    model = solve(data, target=volume * (1 + 1e-6))
    source = f"MINLPLib or [2] in the README, {name}"
    assert Published(volume, source).matches(model.objective_value)
    check(data, model)


@pytest.mark.parametrize(
    ("name", "volume"),
    [("kall_ellipsoids_tc02c", 74.574694), ("kall_ellipsoids_tc05a", 38.470309)],
)
def test_better_than_published(name: str, volume: float):
    data = load(name)
    model = solve(data, target=volume * (1 + 1e-6))
    assert model.objective_value <= volume * (1 + 1e-4)
    check(data, model)
