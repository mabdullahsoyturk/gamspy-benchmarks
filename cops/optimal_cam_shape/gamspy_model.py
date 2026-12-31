"""Optimal cam shape: find the shape of a cam that opens a valve as far as possible."""

import math
import sys

import gamspy as gp

from cops.optimal_cam_shape.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    n = data.directions
    angle = 2 * math.pi / 5 / (n + 1)  # between two directions

    # Sets
    # The shape can be chosen in directions 1 to n. The round part comes before them,
    # and the tip and the other side come after them.
    i = gp.Set(m, "i", records=range(-1, n + 3), description="directions, in order")
    side = gp.Set(
        m,
        "side",
        domain=i,
        records=range(1, n + 1),
        description="directions in which the radius can be chosen",
    )

    # Variables
    radius = gp.Variable(
        m, "radius", domain=i, description="radius of the cam in direction i"
    )
    radius.lo[i] = data.smallest
    radius.up[i] = data.largest
    radius.fx["-1"] = data.smallest
    radius.fx["0"] = data.smallest
    radius.fx[str(n + 1)] = data.largest
    radius.l[side] = (data.smallest + data.largest) / 2

    # Equations
    convex = gp.Equation(
        m, "convex", domain=i, description="the cam has no dent in direction i"
    )
    convex[i].where[~i.first & ~i.last] = 2 * math.cos(angle) * radius[i - 1] * radius[
        i + 1
    ] <= radius[i] * (radius[i - 1] + radius[i + 1])

    rise = gp.Equation(
        m, "rise", domain=i, description="the radius does not grow too fast"
    )
    rise[i].where[~i.last] = radius[i + 1] - radius[i] <= data.slope * angle

    fall = gp.Equation(
        m, "fall", domain=i, description="the radius does not shrink too fast"
    )
    fall[i].where[~i.last] = radius[i] - radius[i + 1] <= data.slope * angle

    symmetric = gp.Equation(
        m, "symmetric", description="the cam is the same on both sides of its tip"
    )
    symmetric[...] = radius[str(n + 2)] == radius[str(n)]

    return gp.Model(
        m,
        "optimal_cam_shape",
        equations=[convex, rise, fall, symmetric],
        problem="NLP",
        sense="max",
        objective=math.pi * data.valve**2 / n * gp.Sum(side, radius[side]),
    )


def main(directions: str = "300") -> None:
    model = build_model(load(directions))
    model.solve()

    # The solver for this type of model finds local optima.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found for {directions} directions: {model.status.name}")

    print(f"{directions} directions: valve opening {model.objective_value:.6g}")


if __name__ == "__main__":
    main(*sys.argv[1:])
