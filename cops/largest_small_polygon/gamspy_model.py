"""Largest small polygon: maximize the area of a polygon whose diameter is at most 1."""

import math
import sys

import gamspy as gp

from cops.largest_small_polygon.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(
        m, "i", records=range(1, data.sides + 1), description="corners, in order"
    )
    j = gp.Alias(m, "j", alias_with=i)

    # Variables
    # A corner is given by its distance and direction from the last corner.
    radius = gp.Variable(
        m,
        "radius",
        type="positive",
        domain=i,
        description="distance of corner i from the last corner",
    )
    angle = gp.Variable(
        m,
        "angle",
        type="positive",
        domain=i,
        description="direction of corner i, seen from the last corner",
    )
    radius.up[i] = 1
    angle.up[i] = math.pi
    radius.fx[i].where[i.last] = 0
    angle.fx[i].where[i.last] = math.pi

    # The solver starts from the regular polygon, which has equal sides and angles.
    angle.l[i] = math.pi * gp.Ord(i) / data.sides
    radius.l[i].where[~i.last] = gp.math.sin(math.pi * gp.Ord(i) / data.sides)

    # Equations
    # The distance to the last corner is the radius, which already has a bound.
    diameter = gp.Equation(
        m,
        "diameter",
        domain=[i, j],
        description="corners i and j are at most 1 apart",
    )
    diameter[i, j].where[(gp.Ord(i) < gp.Ord(j)) & ~j.last] = (
        gp.math.sqr(radius[i])
        + gp.math.sqr(radius[j])
        - 2 * radius[i] * radius[j] * gp.math.cos(angle[j] - angle[i])
        <= 1
    )

    order = gp.Equation(
        m, "order", domain=i, description="the corners are in order of direction"
    )
    order[i].where[~i.last] = angle[i] <= angle[i + 1]

    # Lines from the last corner to all others divide the polygon into triangles.
    area = gp.Sum(
        i.where[~i.last],
        radius[i] * radius[i + 1] * gp.math.sin(angle[i + 1] - angle[i]) / 2,
    )
    return gp.Model(
        m,
        "largest_small_polygon",
        equations=[diameter, order],
        problem="NLP",
        sense="max",
        objective=area,
    )


def get_corners(model: gp.Model) -> list[tuple[float, float]]:
    """Return the x and y coordinates of the corners, in order."""
    radius = model.container["radius"].records["level"]
    angle = model.container["angle"].records["level"]
    return [
        (r * math.cos(a), r * math.sin(a)) for r, a in zip(radius, angle, strict=True)
    ]


def main(sides: str = "10") -> None:
    model = build_model(load(sides))
    model.solve()

    # The solver for this type of model finds local optima.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found for {sides} sides: {model.status.name}")

    print(f"{sides} sides: area {model.objective_value:.6f}")
    for x, y in get_corners(model):
        print(f"Corner at ({x:.4f}, {y:.4f})")


if __name__ == "__main__":
    main(*sys.argv[1:])
