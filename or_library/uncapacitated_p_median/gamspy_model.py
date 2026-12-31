"""Uncapacitated p-median: choose p medians that are close to all vertices."""

import sys

import gamspy as gp

from or_library.uncapacitated_p_median.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.vertices, description="vertices")
    j = gp.Alias(m, "j", i)

    # Parameters
    distance = gp.Parameter(
        m,
        "distance",
        domain=[i, j],
        records=data.distances,
        description="length of the shortest path from vertex i to vertex j",
    )

    # Variables
    median = gp.Variable(
        m, "median", type="binary", domain=j, description="1 if vertex j is a median"
    )
    assign = gp.Variable(
        m,
        "assign",
        type="positive",
        domain=[i, j],
        description="share of vertex i that is assigned to median j",
    )

    # Equations
    assign_all = gp.Equation(m, "assign_all", domain=i)
    assign_all[i] = gp.Sum(j, assign[i, j]) == 1
    only_medians = gp.Equation(
        m,
        "only_medians",
        domain=[i, j],
        description="vertices are only assigned to medians",
    )
    only_medians[i, j] = assign[i, j] <= median[j]
    count_medians = gp.Equation(m, "count_medians")
    count_medians[...] = gp.Sum(j, median[j]) == data.p

    return gp.Model(
        m,
        "uncapacitated_p_median",
        equations=[assign_all, only_medians, count_medians],
        problem="MIP",
        sense="min",
        objective=gp.Sum((i, j), distance[i, j] * assign[i, j]),
    )


def main(name: str = "pmed1") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    median = model.container["median"].records
    chosen = median.loc[median["level"] > 0.5, "j"]
    print(f"{name}: total distance {model.objective_value:.0f}")
    print(f"Medians: {', '.join(chosen)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
