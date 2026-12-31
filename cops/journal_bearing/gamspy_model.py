"""Journal bearing: find the pressure in the oil between a shaft and its bearing."""

import sys

import gamspy as gp

from cops.journal_bearing.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets: points 1, 2, ... are inside, and the first and last ones are on the boundary
    i = gp.Set(m, "i", records=range(data.around + 2), description="points around")
    j = gp.Set(m, "j", records=range(data.along + 2), description="points along")

    # Parameters
    push = gp.Parameter(
        m, "push", domain=i, records=data.push, description="push of the shaft at i"
    )
    weight_around = gp.Parameter(
        m,
        "weight_around",
        domain=i,
        records=data.weight_around,
        description="weight of the slope from i to the next point around the shaft",
    )
    weight_along = gp.Parameter(
        m,
        "weight_along",
        domain=i,
        records=data.weight_along,
        description="weight of the slopes along the shaft at i",
    )

    # Variables
    pressure = gp.Variable(
        m,
        "pressure",
        type="positive",
        domain=[i, j],
        description="pressure at point (i, j)",
    )
    pressure.l[i, j] = gp.math.Max(push[i], 0)
    pressure.fx[i, j].where[i.first | i.last | j.first | j.last] = 0

    # Objective: a sum over the lines between neighboring points
    slope_around = (pressure[i + 1, j] - pressure[i, j]) / data.width
    slope_along = (pressure[i, j + 1] - pressure[i, j]) / data.height
    steepness = gp.Sum(
        [i, j],
        (weight_around[i] * gp.math.sqr(slope_around)).where[~i.last]
        + (weight_along[i] * gp.math.sqr(slope_along)).where[~j.last],
    )
    total = gp.Sum([i, j], push[i] * pressure[i, j])

    return gp.Model(
        m,
        "journal_bearing",
        problem="QCP",
        sense="min",
        objective=data.width * data.height * (steepness / 2 - total),
    )


def main(around: str = "21", along: str = "21") -> None:
    model = build_model(load(around, along))
    model.solve()

    # The problem is convex, so a local optimum is also a global one.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found for {around} x {along}: {model.status.name}")

    print(f"{around} x {along} points: objective {model.objective_value:.6g}")
    pressure = model.container["pressure"].toDense()
    print(f"Highest pressure: {pressure.max():.4f}")


if __name__ == "__main__":
    main(*sys.argv[1:])
