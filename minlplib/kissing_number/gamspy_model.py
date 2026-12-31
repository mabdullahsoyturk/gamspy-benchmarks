"""Kissing number: balls that touch a central ball, as far apart as possible."""

import itertools
import sys

import gamspy as gp
import numpy as np

from minlplib.kissing_number.data_loader import Data, load

RANDOM_STARTS = 10


def build_model(data: Data, start: np.ndarray) -> gp.Model:
    """Build the model. The start has one row for each ball."""
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=range(1, data.balls + 1), description="balls")
    j = gp.Alias(m, "j", i)
    k = gp.Set(m, "k", records=range(1, data.dimension + 1), description="dimensions")

    # Variables. The central ball has a radius of 1/2 and lies at 0, and so the
    # centers of the others have a distance of 1 from it.
    x = gp.Variable(m, "x", domain=[i, k], description="centers of the balls")
    x.setRecords(start)
    x.lo[i, k] = -1
    x.up[i, k] = 1
    distance = gp.Variable(
        m, "distance", description="smallest squared distance of two balls"
    )
    distance.lo[...] = 0
    distance.up[...] = 4

    # Equations
    touch = gp.Equation(
        m, "touch", domain=i, description="each ball touches the central one"
    )
    touch[i] = gp.Sum(k, gp.math.sqr(x[i, k])) == 1
    apart = gp.Equation(
        m, "apart", domain=[i, j], description="two balls aren't too close"
    )
    apart[i, j].where[gp.Ord(i) < gp.Ord(j)] = (
        gp.Sum(k, gp.math.sqr(x[i, k] - x[j, k])) >= distance
    )

    return gp.Model(
        m,
        "kissing_number",
        equations=m.getEquations(),
        problem=gp.Problem.NLP,
        sense=gp.Sense.MAX,
        objective=distance,
    )


def known_arrangement(dimension: int) -> np.ndarray:
    """Place balls at all points with two coordinates of the same size and zeros."""
    points = []
    for first, second in itertools.combinations(range(dimension), 2):
        for signs in itertools.product([-1, 1], repeat=2):
            point = np.zeros(dimension)
            point[[first, second]] = signs
            points.append(point / np.sqrt(2))
    return np.array(points)


def choose_starts(data: Data, count: int) -> list[np.ndarray]:
    """Choose random points on the sphere, always the same ones.

    The known arrangement comes first if it has the right number of balls.
    """
    random = np.random.default_rng(0)
    points = random.normal(size=(count, data.balls, data.dimension))
    starts = list(points / np.linalg.norm(points, axis=2, keepdims=True))
    known = known_arrangement(data.dimension)
    return [known, *starts] if len(known) == data.balls else starts


def solve(data: Data, starts: list[np.ndarray]) -> gp.Model:
    """Solve the model from each start and return it with the best solution."""
    models = [build_model(data, start) for start in starts]
    for model in models:
        model.solve()
    solved = [
        model
        for model in models
        if model.status in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal)
    ]
    if not solved:
        sys.exit("No optimal solution found")
    return max(solved, key=lambda model: model.objective_value)


def main() -> None:
    name = sys.argv[1] if len(sys.argv) > 1 else "knp3-12"
    data = load(name)
    model = solve(data, choose_starts(data, RANDOM_STARTS))

    print(f"Smallest squared distance: {model.objective_value:.6f}")
    fit = "fit" if model.objective_value >= 1 - 1e-6 else "were not shown to fit"
    print(f"{data.balls} balls {fit} in dimension {data.dimension}")


if __name__ == "__main__":
    main()
