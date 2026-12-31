"""Circle cutting: cut circles from a rectangle that is as small as possible."""

import sys
from math import pi

import gamspy as gp
import numpy as np

from minlplib.circles_in_rectangle.data_loader import Data, load

STARTS = 200


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    circles = range(1, len(data.radii) + 1)
    sides = ["width", "length"]

    # Sets
    i = gp.Set(m, "i", records=circles, description="circles")
    j = gp.Alias(m, "j", i)
    d = gp.Set(m, "d", records=sides, description="directions")

    # Parameters
    radius = gp.Parameter(
        m,
        "radius",
        domain=i,
        records=list(zip(circles, data.radii, strict=True)),
        description="of a circle",
    )
    plate = gp.Parameter(
        m,
        "plate",
        domain=d,
        records=list(zip(sides, data.plate, strict=True)),
        description="largest side",
    )

    # Variables
    center = gp.Variable(m, "center", domain=[i, d], description="of a circle")
    side = gp.Variable(m, "side", domain=d, description="of the rectangle")
    center.lo[i, d] = radius[i]
    center.up[i, d] = plate[d] - radius[i]
    side.lo[d] = 2 * max(data.radii)
    side.up[d] = plate[d]

    # Equations
    inside = gp.Equation(
        m, "inside", domain=[i, d], description="circles are in the rectangle"
    )
    inside[i, d] = center[i, d] + radius[i] <= side[d]
    apart = gp.Equation(m, "apart", domain=[i, j], description="circles don't overlap")
    apart[i, j].where[gp.Ord(i) < gp.Ord(j)] = gp.Sum(
        d, gp.math.sqr(center[i, d] - center[j, d])
    ) >= gp.math.sqr(radius[i] + radius[j])

    # Objective
    return gp.Model(
        m,
        "circles_in_rectangle",
        equations=m.getEquations(),
        problem=gp.Problem.QCP,
        sense=gp.Sense.MIN,
        objective=side["width"] * side["length"] - pi * gp.Sum(i, radius[i] ** 2),
    )


def solve(data: Data, target: float = 0) -> gp.Model:
    """Return the best solution from random starts. Stop early at the target."""
    model = build_model(data)
    m = model.container
    i, d, center, side = m["i"], m["d"], m["center"], m["side"]
    place = gp.Parameter(m, "place", domain=[i, d], description="start of a circle")
    size = gp.Parameter(m, "size", domain=d, description="start of the rectangle")

    def solve_from(places: np.ndarray, sizes: np.ndarray) -> float:
        """Return the waste if the solver starts from here."""
        place.setRecords(places)
        size.setRecords(sizes)
        center.l[i, d] = place[i, d]
        side.l[d] = size[d]
        model.solve(solver="CONOPT")
        solved = model.status in (
            gp.ModelStatus.OptimalLocal,
            gp.ModelStatus.OptimalGlobal,
        )
        return model.objective_value if solved else float("inf")

    rng = np.random.default_rng(1)
    radii, plate = np.array(data.radii)[:, None], np.array(data.plate)
    best, best_solution = float("inf"), None
    for _ in range(STARTS):
        waste = solve_from(rng.uniform(radii, plate - radii), plate)
        if waste < best:
            best, best_solution = waste, (center.toDense(), side.toDense())
        if best <= target:
            return model
    if best_solution is None:
        sys.exit("No solution found")
    # Go back to the best solution.
    if solve_from(*best_solution) > best + 1e-6:
        raise RuntimeError("The solver didn't stay at the best solution")
    return model


def main() -> None:
    data = load(*sys.argv[1:2])
    model = solve(data)

    side = model.container["side"].toDict()
    print(f"Waste: {model.objective_value:.6f}")
    print(f"Rectangle: {side['width']:.4f} by {side['length']:.4f}")
    centers = model.container["center"].toDense()
    for number, (radius, (x, y)) in enumerate(
        zip(data.radii, centers, strict=True), start=1
    ):
        print(f"Circle {number}: radius {radius}, center ({x:.4f}, {y:.4f})")


if __name__ == "__main__":
    main()
