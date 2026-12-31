"""Elastic-plastic torsion: find the stress in a long bar when it is twisted."""

import sys

import gamspy as gp

from cops.elastic_plastic_torsion.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets: points 1, 2, ... are inside, and the first and last ones are on the boundary
    i = gp.Set(m, "i", records=range(data.across + 2), description="points across")
    j = gp.Set(m, "j", records=range(data.up + 2), description="points up")

    # Parameters
    width = 1 / (data.across + 1)
    height = 1 / (data.up + 1)
    distance = gp.Parameter(
        m, "distance", domain=[i, j], description="distance to the boundary"
    )
    x = (gp.Ord(i) - 1) * width
    y = (gp.Ord(j) - 1) * height
    distance[i, j] = gp.math.Min(x, 1 - x, y, 1 - y)

    # Variables
    stress = gp.Variable(
        m, "stress", domain=[i, j], description="stress potential at point (i, j)"
    )
    # This also makes it 0 on the boundary.
    stress.lo[i, j] = -distance[i, j]
    stress.up[i, j] = distance[i, j]
    stress.l[i, j] = distance[i, j]

    # Objective: a sum over the lines between neighboring points
    slope_across = (stress[i + 1, j] - stress[i, j]) / width
    slope_up = (stress[i, j + 1] - stress[i, j]) / height
    steepness = gp.Sum(
        [i, j],
        gp.math.sqr(slope_across).where[~i.last] + gp.math.sqr(slope_up).where[~j.last],
    )
    total = gp.Sum([i, j], stress[i, j])

    return gp.Model(
        m,
        "elastic_plastic_torsion",
        problem="QCP",
        sense="min",
        objective=width * height * (steepness / 2 - data.twist * total),
    )


def main(across: str = "20", up: str = "20") -> None:
    model = build_model(load(across, up))
    model.solve()

    # The problem is convex, so a local optimum is also a global one.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found for {across} x {up}: {model.status.name}")

    print(f"{across} x {up} points: objective {model.objective_value:.6g}")
    stress = model.container["stress"].toDense()
    print(f"Highest stress potential: {stress.max():.4f}")


if __name__ == "__main__":
    main(*sys.argv[1:])
