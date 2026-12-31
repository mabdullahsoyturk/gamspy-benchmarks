"""Capacitated p-median: assign customers to p medians with limited capacity."""

import sys

import gamspy as gp

from or_library.capacitated_p_median.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.customers["customer"], description="customers")
    j = gp.Alias(m, "j", i)

    # Parameters
    demand = gp.Parameter(
        m, "demand", domain=i, records=data.customers[["customer", "demand"]]
    )
    distance = gp.Parameter(m, "distance", domain=[i, j], records=data.distances)

    # Variables
    median = gp.Variable(
        m, "median", type="binary", domain=j, description="1 if customer j is a median"
    )
    assign = gp.Variable(
        m,
        "assign",
        type="binary",
        domain=[i, j],
        description="1 if customer i is assigned to median j",
    )

    # Equations
    assign_all = gp.Equation(m, "assign_all", domain=i)
    assign_all[i] = gp.Sum(j, assign[i, j]) == 1
    limit_demand = gp.Equation(
        m,
        "limit_demand",
        domain=j,
        description="the customers of a median don't need more than its capacity",
    )
    limit_demand[j] = gp.Sum(i, demand[i] * assign[i, j]) <= data.capacity * median[j]
    count_medians = gp.Equation(m, "count_medians")
    count_medians[...] = gp.Sum(j, median[j]) == data.p

    # This constraint follows from the others, but it helps the solver.
    only_medians = gp.Equation(
        m,
        "only_medians",
        domain=[i, j],
        description="customers are only assigned to medians",
    )
    only_medians[i, j] = assign[i, j] <= median[j]

    return gp.Model(
        m,
        "capacitated_p_median",
        equations=[assign_all, limit_demand, count_medians, only_medians],
        problem="MIP",
        sense="min",
        objective=gp.Sum((i, j), distance[i, j] * assign[i, j]),
    )


def get_assignment(model: gp.Model) -> dict[int, int]:
    """Return the median of each customer."""
    assign = model.container["assign"].records
    chosen = assign.loc[assign["level"] > 0.5].iloc[:, :2].astype(int)
    return dict(chosen.itertuples(index=False, name=None))


def main(name: str = "pmedcap1-1") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total distance {model.objective_value:.0f}")
    assignment = get_assignment(model)
    for median in sorted(set(assignment.values())):
        customers = [str(i) for i, j in assignment.items() if j == median]
        print(f"Median {median}: customers {', '.join(customers)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
