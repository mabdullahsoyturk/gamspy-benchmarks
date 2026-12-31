"""Unequal circles: pack the largest area of circles into a circular container."""

import math
import sys

import gamspy as gp

from or_library.unequal_circles.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    size = data.container_radius
    # Leave out the circles that are larger than the container.
    circles = data.circles[data.circles["radius"] <= size]

    # Sets
    i = gp.Set(m, "i", records=circles["circle"], description="circles")
    j = gp.Alias(m, "j", i)
    pairs = gp.Set(m, "pairs", domain=[i, j], description="each pair of circles, once")
    pairs[i, j] = i.val < j.val

    # Parameters
    radius = gp.Parameter(m, "radius", domain=i, records=circles)

    # Variables
    pack = gp.Variable(
        m, "pack", type="binary", domain=i, description="1 if circle i is packed"
    )
    x = gp.Variable(m, "x", domain=i, description="x of the center of circle i")
    y = gp.Variable(m, "y", domain=i, description="y of the center of circle i")
    x.lo[i] = -(size - radius[i])
    x.up[i] = size - radius[i]
    y.lo[i] = -(size - radius[i])
    y.up[i] = size - radius[i]

    # Equations
    in_container = gp.Equation(m, "in_container", domain=i)
    in_container[i] = x[i] ** 2 + y[i] ** 2 <= (size - radius[i]) ** 2
    no_overlap = gp.Equation(
        m,
        "no_overlap",
        domain=[i, j],
        description="the centers of two packed circles are far enough from each other",
    )
    no_overlap[pairs[i, j]] = (x[i] - x[j]) ** 2 + (y[i] - y[j]) ** 2 >= (
        radius[i] + radius[j]
    ) ** 2 * (pack[i] + pack[j] - 1)

    # These two constraints follow from the others, but they help the solver.
    area = gp.Sum(i, math.pi * radius[i] ** 2 * pack[i])
    limit_area = gp.Equation(m, "limit_area")
    limit_area[...] = area <= math.pi * size**2
    equations = [in_container, no_overlap, limit_area]
    too_large = gp.Equation(
        m,
        "too_large",
        domain=[i, j],
        description="two circles that are too large together aren't both packed",
    )
    too_large[pairs[i, j]].where[radius[i] + radius[j] > size] = pack[i] + pack[j] <= 1
    if circles["radius"].nlargest(2).sum() > size:
        equations.append(too_large)

    return gp.Model(
        m,
        "unequal_circles",
        equations=equations,
        problem="MIQCP",
        sense="max",
        objective=area,
    )


def get_centers(model: gp.Model) -> dict[int, tuple[float, float]]:
    """Return the center of each packed circle."""
    records = model.container["pack"].records
    packed = records.loc[records["level"] > 0.5, "i"]
    x = model.container["x"].records.set_index("i")["level"]
    y = model.container["y"].records.set_index("i")["level"]
    return {int(circle): (x[circle], y[circle]) for circle in packed}


def main(name: str = "circle1-1", solver: str = "SBB") -> None:
    data = load(name)
    model = build_model(data)
    model.solve(solver=solver, options=gp.Options(relative_optimality_gap=0))

    # SBB can't prove that a solution of this model is optimal. BARON and SCIP can.
    if model.status == gp.ModelStatus.OptimalGlobal:
        print(f"{name}: optimal area {model.objective_value:.4f}")
    elif model.status in (gp.ModelStatus.Integer, gp.ModelStatus.OptimalLocal):
        print(f"{name}: area {model.objective_value:.4f}, not proven to be optimal")
    else:
        sys.exit(f"{name} was not solved: {model.status.name}")

    radii = data.circles.set_index("circle")["radius"]
    for circle, (x, y) in get_centers(model).items():
        print(f"Circle {circle} (radius {radii[circle]}) at ({x:.3f}, {y:.3f})")


if __name__ == "__main__":
    main(*sys.argv[1:])
