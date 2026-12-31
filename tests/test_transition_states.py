import numpy as np
import pytest

from common.transition_states import (
    Energy,
    Mesh,
    find_end,
    find_mountain_pass,
    load_mesh,
    make_energy,
)


def make_problem(name: str) -> tuple[Mesh, Energy]:
    if name == "lane_emden":
        mesh = load_mesh("rectangle")
        return mesh, make_energy(mesh, a=1, b=0, c=1)
    if name == "dirichlet":
        mesh = load_mesh("circle")
        return mesh, make_energy(mesh, a=0.01, b=1, c=1)
    mesh = load_mesh("circle_rec")
    return mesh, make_energy(mesh, a=1, b=0, c=np.hypot(*mesh.points.T))


@pytest.mark.parametrize(
    ("name", "nodes", "triangles", "area"),
    [
        ("rectangle", 545, 1024, 4),
        ("circle", 531, 978, np.pi),
        ("circle_rec", 398, 668, np.pi - 1),
    ],
)
def test_load_mesh(name, nodes, triangles, area):
    mesh = load_mesh(name)
    assert mesh.points.shape == (nodes, 2)
    assert mesh.triangles.shape == (triangles, 3)
    assert ((mesh.bump == 0) == mesh.boundary).all()
    # With a = c = 0, the energy of the function that is 1 everywhere is half the area.
    everywhere = Mesh(mesh.points, mesh.triangles, np.zeros(nodes, bool), mesh.bump)
    half = make_energy(everywhere, a=0, b=1, c=0).value(np.ones(nodes))
    assert 2 * half == pytest.approx(area, rel=0.005)


@pytest.mark.parametrize(
    ("a", "b", "c", "exact"),
    [
        (1, 0, 0, 128 / 45),
        (0, 1, 0, (16 / 15) ** 2 / 2),
        (0, 0, 1, -((256 / 315) ** 2) / 4),
    ],
)
def test_energy(a, b, c, exact):
    # The integrals for u = (1 - x^2) * (1 - y^2) on the square from -1 to 1
    mesh = load_mesh("rectangle")
    x, y = mesh.points[~mesh.boundary].T
    energy = make_energy(mesh, a, b, c)
    assert energy.value((1 - x**2) * (1 - y**2)) == pytest.approx(exact, rel=0.01)


@pytest.mark.parametrize("name", ["lane_emden", "dirichlet", "henon"])
def test_find_end(name):
    mesh, energy = make_problem(name)
    end = find_end(mesh, energy)
    assert energy.value(end) == pytest.approx(0, abs=1e-9)
    assert energy.value(0.99 * end) > 0 > energy.value(1.01 * end)


@pytest.mark.parametrize(
    ("name", "value"),
    [("lane_emden", 9.34744), ("dirichlet", 0.030212), ("henon", 132.531)],
)
def test_find_mountain_pass(name, value):
    _, energy = make_problem(name)
    found, u = find_mountain_pass(energy)
    assert found == pytest.approx(value, rel=1e-5)
    assert energy.value(u) == pytest.approx(found)

    # At a mountain pass, the ground is level and falls in one direction only.
    stiffness, weight = energy.stiffness.to_numpy(), energy.weight.to_numpy()
    assert stiffness @ u == pytest.approx(weight * u**3, abs=1e-6)
    curvature = np.linalg.eigvalsh(stiffness - np.diag(3 * weight * u**2))
    assert (curvature < 0).sum() == 1
