"""Points in a square: points that are as far apart as possible."""

import sys

import gamspy as gp
import numpy as np

from minlplib.points_in_a_square.data_loader import load

STARTS = 100


def build_model(points: int, start: np.ndarray) -> gp.Model:
    """Build the model. The start has one row for each point."""
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=range(1, points + 1), description="points")
    j = gp.Alias(m, "j", i)
    k = gp.Set(m, "k", records=["x", "y"], description="coordinates")

    # Variables
    position = gp.Variable(m, "position", domain=[i, k], description="in the square")
    position.setRecords(start)
    position.lo[i, k] = 0
    position.up[i, k] = 1
    distance = gp.Variable(
        m, "distance", description="smallest squared distance of two points"
    )
    distance.lo[...] = 0

    # Equations
    apart = gp.Equation(
        m, "apart", domain=[i, j], description="two points aren't too close"
    )
    apart[i, j].where[gp.Ord(i) < gp.Ord(j)] = (
        gp.Sum(k, gp.math.sqr(position[i, k] - position[j, k])) >= distance
    )

    return gp.Model(
        m,
        "points_in_a_square",
        equations=m.getEquations(),
        problem=gp.Problem.NLP,
        sense=gp.Sense.MAX,
        objective=distance,
    )


def choose_starts(points: int, count: int) -> list[np.ndarray]:
    """Choose random points in the square, always the same ones."""
    return list(np.random.default_rng(0).random((count, points, 2)))


def solve(points: int, starts: list[np.ndarray]) -> gp.Model:
    """Solve the model from each start and return it with the best solution."""
    best = None
    for start in starts:
        model = build_model(points, start)
        model.solve()
        solved = model.status in (
            gp.ModelStatus.OptimalLocal,
            gp.ModelStatus.OptimalGlobal,
        )
        if solved and (best is None or model.objective_value > best.objective_value):
            best = model
    if best is None:
        sys.exit("No optimal solution found")
    return best


def main() -> None:
    points = load(sys.argv[1] if len(sys.argv) > 1 else "pointpack08")
    model = solve(points, choose_starts(points, STARTS))

    print(f"Smallest squared distance: {model.objective_value:.6f}")
    print(f"Smallest distance: {model.objective_value**0.5:.6f}")
    for number, (x, y) in enumerate(model.container["position"].toDense(), start=1):
        print(f"Point {number}: {x:.4f}, {y:.4f}")


if __name__ == "__main__":
    main()
