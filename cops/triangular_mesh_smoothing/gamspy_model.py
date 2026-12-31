"""Triangular mesh smoothing: move the points of a mesh to get well-shaped triangles."""

import math
import sys

import gamspy as gp

from cops.triangular_mesh_smoothing.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    p = gp.Set(m, "p", records=range(len(data.position)), description="points")
    q = gp.Alias(m, "q", alias_with=p)
    t = gp.Set(m, "t", records=range(len(data.corners)), description="triangles")
    a = gp.Set(m, "a", records=["x", "y"], description="axes")
    side = gp.Set(
        m,
        "side",
        domain=[t, p, q],
        records=data.sides,
        description="sides of triangle t from p to q, counterclockwise",
    )
    fixed = gp.Set(
        m, "fixed", domain=p, records=data.fixed, description="points that can't move"
    )

    # Variables
    position = gp.Variable(
        m,
        "position",
        domain=[p, a],
        records=data.position,
        description="coordinate a of point p",
    )
    position.fx[fixed[p], a] = position.l[p, a]
    area = gp.Variable(m, "area", domain=t, description="area of triangle t")
    area.lo[t] = data.min_area

    # Equations
    x, y = position[p, "x"], position[p, "y"]
    next_x, next_y = position[q, "x"], position[q, "y"]
    measure = gp.Equation(m, "measure", domain=t, description="area of each triangle")
    measure[t] = 2 * area[t] == gp.Sum(side[t, p, q], x * next_y - next_x * y)
    area.l[t] = (
        gp.Sum(
            side[t, p, q],
            position.l[p, "x"] * position.l[q, "y"]
            - position.l[q, "x"] * position.l[p, "y"],
        )
        / 2
    )

    # Objective: 1 for a triangle with equal sides, and more for all others
    squared_sides = gp.Sum(
        [side[t, p, q], a], gp.math.sqr(position[p, a] - position[q, a])
    )
    badness = squared_sides / (4 * math.sqrt(3) * area[t])

    return gp.Model(
        m,
        "triangular_mesh_smoothing",
        equations=[measure],
        problem="NLP",
        sense="min",
        objective=gp.Sum(t, badness),
    )


def main(name: str = "pacman") -> None:
    data = load(name)
    model = build_model(data)
    model.solve()

    # The solver for this type of model finds local optima.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found for {name}: {model.status.name}")

    average = model.objective_value / len(data.corners)
    print(f"{name}: objective {model.objective_value:.6g}")
    print(f"{average:.4f} for each triangle on average (1 is the best possible value)")


if __name__ == "__main__":
    main(*sys.argv[1:])
