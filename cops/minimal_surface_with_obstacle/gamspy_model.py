"""Minimal surface with obstacle: stretch a surface over a block, with minimal area."""

import sys

import gamspy as gp

from cops.minimal_surface_with_obstacle.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets: points 1, 2, ... are inside, and the first and last ones are on the frame
    i = gp.Set(m, "i", records=range(data.across + 2), description="points across")
    j = gp.Set(m, "j", records=range(data.up + 2), description="points up")

    # Parameters
    width = 1 / (data.across + 1)
    height = 1 / (data.up + 1)
    frame = gp.Parameter(
        m, "frame", domain=i, records=data.frame, description="height of the frame at i"
    )
    obstacle = gp.Parameter(
        m,
        "obstacle",
        domain=[i, j],
        records=data.obstacle,
        description="height of the obstacle at (i, j)",
    )

    # Variables
    surface = gp.Variable(
        m, "surface", domain=[i, j], description="height of the surface at (i, j)"
    )
    surface.lo[i, j] = obstacle[i, j]
    surface.l[i, j] = frame[i]
    surface.fx[i, j].where[j.first | j.last] = frame[i]
    surface.fx[i, j].where[i.first | i.last] = 0

    # Objective: each square of the grid has two triangles
    def area(corner, across, up):
        """Area above a triangle. The first corner is the one with the right angle."""
        slope_across = (surface[across] - surface[corner]) / width
        slope_up = (surface[up] - surface[corner]) / height
        slopes = gp.math.sqr(slope_across) + gp.math.sqr(slope_up)
        return width * height / 2 * gp.math.sqrt(1 + slopes)

    square = gp.Domain(i, j).where[~i.last & ~j.last]
    lower = area((i, j), (i + 1, j), (i, j + 1))
    upper = area((i + 1, j + 1), (i, j + 1), (i + 1, j))

    return gp.Model(
        m,
        "minimal_surface_with_obstacle",
        problem="NLP",
        sense="min",
        objective=gp.Sum(square, lower + upper),
    )


def main(across: str = "25", up: str = "25") -> None:
    model = build_model(load(across, up))
    model.solve()

    # The problem is convex, so a local optimum is also a global one.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found for {across} x {up}: {model.status.name}")

    print(f"{across} x {up} points: area {model.objective_value:.6g}")


if __name__ == "__main__":
    main(*sys.argv[1:])
