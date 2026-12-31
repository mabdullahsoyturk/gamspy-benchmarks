"""Unequal rectangles: pack the largest area of rectangles into a circle."""

import math
import sys

import gamspy as gp

from or_library.unequal_rectangles.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    radius = data.radius
    # Leave out the rectangles that are too large for the circle.
    fits = data.rectangles["length"] ** 2 + data.rectangles["width"] ** 2 <= (
        (2 * radius) ** 2
    )
    rectangles = data.rectangles[fits]

    # Sets
    i = gp.Set(m, "i", records=rectangles["rectangle"], description="rectangles")
    j = gp.Alias(m, "j", i)
    different = gp.Set(
        m, "different", domain=[i, j], description="two different rectangles"
    )
    different[i, j] = i.val != j.val
    pairs = gp.Set(
        m, "pairs", domain=[i, j], description="each pair of rectangles, once"
    )
    pairs[i, j] = i.val < j.val

    # Parameters
    length = gp.Parameter(
        m, "length", domain=i, records=rectangles[["rectangle", "length"]]
    )
    width = gp.Parameter(
        m, "width", domain=i, records=rectangles[["rectangle", "width"]]
    )
    max_x = gp.Parameter(
        m, "max_x", domain=i, description="largest x of the center of rectangle i"
    )
    max_x[i] = gp.math.sqrt(radius**2 - (width[i] / 2) ** 2) - length[i] / 2
    max_y = gp.Parameter(
        m, "max_y", domain=i, description="largest y of the center of rectangle i"
    )
    max_y[i] = gp.math.sqrt(radius**2 - (length[i] / 2) ** 2) - width[i] / 2

    # Variables
    pack = gp.Variable(
        m, "pack", type="binary", domain=i, description="1 if rectangle i is packed"
    )
    x = gp.Variable(m, "x", domain=i, description="x of the center of rectangle i")
    y = gp.Variable(m, "y", domain=i, description="y of the center of rectangle i")
    x.lo[i] = -max_x[i]
    x.up[i] = max_x[i]
    y.lo[i] = -max_y[i]
    y.up[i] = max_y[i]
    far_x = gp.Variable(
        m,
        "far_x",
        type="positive",
        domain=i,
        description="how far rectangle i goes from the center of the circle along x",
    )
    far_y = gp.Variable(
        m,
        "far_y",
        type="positive",
        domain=i,
        description="how far rectangle i goes from the center of the circle along y",
    )
    left_of = gp.Variable(
        m,
        "left_of",
        type="binary",
        domain=[i, j],
        description="1 if rectangle i must be to the left of rectangle j",
    )
    below = gp.Variable(
        m,
        "below",
        type="binary",
        domain=[i, j],
        description="1 if rectangle i must be below rectangle j",
    )

    # Equations: all corners are in the circle
    far_right = gp.Equation(m, "far_right", domain=i)
    far_right[i] = far_x[i] >= x[i] + length[i] / 2 * pack[i]
    far_left = gp.Equation(m, "far_left", domain=i)
    far_left[i] = far_x[i] >= -x[i] + length[i] / 2 * pack[i]
    far_up = gp.Equation(m, "far_up", domain=i)
    far_up[i] = far_y[i] >= y[i] + width[i] / 2 * pack[i]
    far_down = gp.Equation(m, "far_down", domain=i)
    far_down[i] = far_y[i] >= -y[i] + width[i] / 2 * pack[i]
    in_circle = gp.Equation(
        m,
        "in_circle",
        domain=i,
        description="the corner that is farthest away is in the circle",
    )
    in_circle[i] = far_x[i] ** 2 + far_y[i] ** 2 <= radius**2

    # Equations: rectangles don't overlap
    separate = gp.Equation(
        m,
        "separate",
        domain=[i, j],
        description="two packed rectangles are next to or above each other",
    )
    separate[pairs[i, j]] = (
        left_of[i, j] + left_of[j, i] + below[i, j] + below[j, i]
        >= pack[i] + pack[j] - 1
    )
    keep_left = gp.Equation(
        m,
        "keep_left",
        domain=[i, j],
        description="rectangle i ends before rectangle j starts, if left_of is 1",
    )
    keep_left[different[i, j]] = x[i] + length[i] / 2 <= x[j] - length[j] / 2 + (
        max_x[i] + length[i] / 2 + max_x[j] + length[j] / 2
    ) * (1 - left_of[i, j])
    keep_below = gp.Equation(
        m,
        "keep_below",
        domain=[i, j],
        description="rectangle i ends before rectangle j starts, if below is 1",
    )
    keep_below[different[i, j]] = y[i] + width[i] / 2 <= y[j] - width[j] / 2 + (
        max_y[i] + width[i] / 2 + max_y[j] + width[j] / 2
    ) * (1 - below[i, j])

    # The packed area can't be larger than the circle. This isn't needed for a correct
    # solution, but it helps the solver to prove that a solution is optimal.
    area = gp.Sum(i, length[i] * width[i] * pack[i])
    limit_area = gp.Equation(m, "limit_area")
    limit_area[...] = area <= math.pi * radius**2

    return gp.Model(
        m,
        "unequal_rectangles",
        equations=m.getEquations(),
        problem="MIQCP",
        sense="max",
        objective=area,
    )


def get_centers(model: gp.Model) -> dict[int, tuple[float, float]]:
    """Return the center of each packed rectangle."""
    records = model.container["pack"].records
    packed = records.loc[records["level"] > 0.5, "i"]
    x = model.container["x"].records.set_index("i")["level"]
    y = model.container["y"].records.set_index("i")["level"]
    return {int(rectangle): (x[rectangle], y[rectangle]) for rectangle in packed}


def main(name: str = "rect1-3") -> None:
    data = load(name)
    model = build_model(data)
    # GAMSPy's default solver for this kind of model is SBB. CPLEX is much faster here.
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: area {model.objective_value:.4f}")
    sizes = data.rectangles.set_index("rectangle")
    for rectangle, (x, y) in get_centers(model).items():
        length, width = sizes.loc[rectangle, ["length", "width"]]
        print(f"Rectangle {rectangle} ({length} x {width}) at ({x:.3f}, {y:.3f})")


if __name__ == "__main__":
    main(*sys.argv[1:])
