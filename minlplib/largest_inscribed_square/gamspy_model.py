"""Largest inscribed square: find four points of a closed curve that form a square."""

import sys
from math import pi

import gamspy as gp
import numpy as np

from minlplib.largest_inscribed_square.data_loader import Curve, load

# Points on the curve for the search of starts, and starts that are tried
GRID = 200
STARTS = 5


def build_model(curve: Curve) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=["a", "b", "c", "d"], description="corners, in order")

    # Parameters
    along = gp.Parameter(
        m,
        "along",
        domain=i,
        records=[("b", 1), ("c", 1)],
        description="1 for the corners at the end of the first side",
    )
    across = gp.Parameter(
        m,
        "across",
        domain=i,
        records=[("c", 1), ("d", 1)],
        description="1 for the corners on the other side of the square",
    )

    # Variables
    angle = gp.Variable(m, "angle", domain=i, description="where a corner is")
    x = gp.Variable(m, "x", description="first corner, to the right")
    y = gp.Variable(m, "y", description="first corner, upwards")
    side_x = gp.Variable(m, "side_x", description="first side, to the right")
    side_y = gp.Variable(m, "side_y", description="first side, upwards")
    angle.lo[i] = -pi
    angle.up[i] = pi

    # Equations. A quarter turn of the first side gives the second one.
    curve_x, curve_y = curve(angle[i], gp.math)
    on_curve_x = gp.Equation(m, "on_curve_x", domain=i, description="corner on curve")
    on_curve_x[i] = curve_x == x + along[i] * side_x - across[i] * side_y
    on_curve_y = gp.Equation(m, "on_curve_y", domain=i, description="corner on curve")
    on_curve_y[i] = curve_y == y + along[i] * side_y + across[i] * side_x

    # Objective
    return gp.Model(
        m,
        "largest_inscribed_square",
        equations=m.getEquations(),
        problem=gp.Problem.DNLP,
        sense=gp.Sense.MAX,
        objective=gp.math.sqr(side_x) + gp.math.sqr(side_y),
    )


def find_starts(curve: Curve) -> list[np.ndarray]:
    """Return the angles of the largest shapes that are nearly squares.

    Each pair of points on a grid is a diagonal. It gives the other two corners of a
    square, and the nearest points of the grid replace them.
    """
    angles = np.linspace(-pi, pi, GRID, endpoint=False)
    x, y = curve(angles, np)
    points = x + 1j * y
    first, third = points[:, None], points[None, :]
    center, half = (first + third) / 2, (third - first) / 2
    second = np.abs((center - 1j * half)[..., None] - points)
    fourth = np.abs((center + 1j * half)[..., None] - points)
    radius = np.abs(half)
    near = second.min(axis=-1) + fourth.min(axis=-1) < 0.15 * radius

    starts, seen = [], set()
    for index in np.argsort(-np.where(near, radius, 0), axis=None):
        a, c = np.unravel_index(index, radius.shape)
        corners = [a, second[a, c].argmin(), c, fourth[a, c].argmin()]
        # The same square appears once for each of its corners.
        if near[a, c] and frozenset(corners) not in seen:
            seen.add(frozenset(corners))
            starts.append(angles[corners])
        if len(starts) == STARTS:
            break
    return starts


def solve(curve: Curve) -> gp.Model:
    """Solve the model from several starts and return the best solution."""
    best = None
    for angles in find_starts(curve):
        model = build_model(curve)
        x, y = (values.tolist() for values in curve(angles, np))
        m = model.container
        m["angle"].l[m["i"]] = gp.Parameter(
            m, "start", domain=m["i"], records=list(zip("abcd", angles, strict=True))
        )[m["i"]]
        m["x"].l[...], m["y"].l[...] = x[0], y[0]
        m["side_x"].l[...], m["side_y"].l[...] = x[1] - x[0], y[1] - y[0]
        model.solve(solver="CONOPT")
        solved = model.status in (
            gp.ModelStatus.OptimalLocal,
            gp.ModelStatus.OptimalGlobal,
        )
        if solved and (best is None or model.objective_value > best.objective_value):
            best = model
    if best is None:
        sys.exit("No square found")
    return best


def main() -> None:
    model = solve(load(*sys.argv[1:2]))

    print(f"Area of the square: {model.objective_value:.6f}")
    m = model.container
    x, y, side_x, side_y = (
        m[name].toValue() for name in ("x", "y", "side_x", "side_y")
    )
    angle = m["angle"].toDict()
    corners = [
        (x, y),
        (x + side_x, y + side_y),
        (x + side_x - side_y, y + side_y + side_x),
        (x - side_y, y + side_x),
    ]
    for name, (corner_x, corner_y) in zip("abcd", corners, strict=True):
        place = f"({corner_x:.4f}, {corner_y:.4f})"
        print(f"Corner {name}: {place} at angle {angle[name]:.4f}")


if __name__ == "__main__":
    main()
