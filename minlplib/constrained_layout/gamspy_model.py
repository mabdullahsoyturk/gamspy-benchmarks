"""Constrained layout: place rectangles inside circles and close to each other."""

import sys

import gamspy as gp

from minlplib.constrained_layout.data_loader import Data, load

OPTIONS = gp.Options(relative_optimality_gap=1e-6)


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    axes = ["x", "y"]
    circles = data.circles

    # Sets
    i = gp.Set(m, "i", records=data.rectangles.index, description="rectangles")
    j = gp.Alias(m, "j", i)
    c = gp.Set(m, "c", records=circles.index, description="circles")
    d = gp.Set(m, "d", records=axes, description="directions")
    k = gp.Set(m, "k", records=["++", "+-", "-+", "--"], description="corners")

    # Parameters
    size = gp.Parameter(
        m,
        "size",
        domain=[i, d],
        records=data.rectangles,
        uels_on_axes=True,
        description="of a rectangle",
    )
    center = gp.Parameter(
        m,
        "center",
        domain=[c, d],
        records=circles[axes],
        uels_on_axes=True,
        description="of a circle",
    )
    radius = gp.Parameter(
        m, "radius", domain=c, records=circles["radius"], description="of a circle"
    )
    weight = gp.Parameter(
        m,
        "weight",
        domain=[i, j],
        records=data.weights,
        description="cost for a distance of 1 between two rectangles",
    )
    side = gp.Parameter(
        m,
        "side",
        domain=[k, d],
        records=[
            (corner, axis, 1 if sign == "+" else -1)
            for corner in k.toList()
            for axis, sign in zip(axes, corner, strict=True)
        ],
        description="1 for the right or upper side and -1 for the other one",
    )
    # The rectangles can't leave the smallest box around all circles.
    low = gp.Parameter(m, "low", domain=[i, d], description="least position")
    high = gp.Parameter(m, "high", domain=[i, d], description="largest position")
    low[i, d] = gp.Smin(c, center[c, d] - radius[c]) + size[i, d] / 2
    high[i, d] = gp.Smax(c, center[c, d] + radius[c]) - size[i, d] / 2

    # Variables
    place = gp.Variable(m, "place", domain=[i, d], description="center of a rectangle")
    distance = gp.Variable(
        m,
        "distance",
        type="positive",
        domain=[i, j, d],
        description="between two centers in one direction",
    )
    before = gp.Variable(
        m,
        "before",
        type="binary",
        domain=[i, j, d],
        description="1 if the first rectangle ends before the second one starts",
    )
    chosen = gp.Variable(
        m,
        "chosen",
        type="binary",
        domain=[i, c],
        description="1 if the rectangle is in the circle",
    )
    place.lo[i, d] = low[i, d]
    place.up[i, d] = high[i, d]

    # Equations
    pair = gp.Ord(i) < gp.Ord(j)
    right = gp.Equation(m, "right", domain=[i, j, d], description="first one is ahead")
    right[i, j, d].where[pair] = distance[i, j, d] >= place[i, d] - place[j, d]
    left = gp.Equation(m, "left", domain=[i, j, d], description="second one is ahead")
    left[i, j, d].where[pair] = distance[i, j, d] >= place[j, d] - place[i, d]

    gap = (size[i, d] + size[j, d]) / 2
    apart = gp.Equation(m, "apart", domain=[i, j, d], description="if one is before")
    apart[i, j, d].where[gp.Ord(i) != gp.Ord(j)] = place[i, d] + gap <= place[j, d] + (
        high[i, d] + gap - low[j, d]
    ) * (1 - before[i, j, d])
    no_overlap = gp.Equation(
        m, "no_overlap", domain=[i, j], description="one is before the other"
    )
    no_overlap[i, j].where[pair] = gp.Sum(d, before[i, j, d] + before[j, i, d]) == 1

    one_circle = gp.Equation(m, "one_circle", domain=i, description="each is in one")
    one_circle[i] = gp.Sum(c, chosen[i, c]) == 1
    corner_place = place[i, d] + side[k, d] * size[i, d] / 2
    # For a rectangle in another circle, no corner is farther away than this.
    farthest = gp.Sum(
        d,
        gp.math.sqr(
            gp.math.Max(
                high[i, d] + size[i, d] / 2 - center[c, d],
                center[c, d] - low[i, d] + size[i, d] / 2,
            )
        ),
    )
    in_circle = gp.Equation(
        m, "in_circle", domain=[i, c, k], description="all corners are in the circle"
    )
    in_circle[i, c, k] = gp.Sum(d, gp.math.sqr(corner_place - center[c, d])) <= (
        gp.math.sqr(radius[c]) + farthest * (1 - chosen[i, c])
    )

    # Objective
    return gp.Model(
        m,
        "constrained_layout",
        equations=m.getEquations(),
        problem=gp.Problem.MIQCP,
        sense=gp.Sense.MIN,
        objective=gp.Sum([i, j, d], weight[i, j] * distance[i, j, d]),
    )


def main() -> None:
    model = build_model(load(*sys.argv[1:2]))
    model.solve(solver="CPLEX", options=OPTIONS)

    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Cost: {model.objective_value:,.2f}")
    m = model.container
    place, chosen = m["place"].toDict(), m["chosen"].toDict()
    for (rectangle, circle), value in chosen.items():
        if value > 0.5:
            x, y = place[rectangle, "x"], place[rectangle, "y"]
            print(f"Rectangle {rectangle}: in {circle}, center ({x:.3f}, {y:.3f})")


if __name__ == "__main__":
    main()
