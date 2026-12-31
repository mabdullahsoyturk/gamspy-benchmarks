"""Multi-demand multidimensional knapsack: choose items within limits and demands."""

import sys

import gamspy as gp

from or_library.multi_demand_multidimensional_knapsack.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(
        m, "i", records=data.capacities["resource"], description="limited resources"
    )
    j = gp.Set(m, "j", records=data.profits["item"], description="items")
    d = gp.Set(m, "d", records=data.demands["target"], description="targets to reach")

    # Parameters
    profit = gp.Parameter(
        m, "profit", domain=j, records=data.profits, description="profit of item j"
    )
    capacity = gp.Parameter(
        m,
        "capacity",
        domain=i,
        records=data.capacities,
        description="available amount of resource i",
    )
    usage = gp.Parameter(
        m,
        "usage",
        domain=[i, j],
        records=data.usage,
        description="amount of resource i that item j takes",
    )
    demand = gp.Parameter(
        m,
        "demand",
        domain=d,
        records=data.demands,
        description="amount that target d needs",
    )
    contribution = gp.Parameter(
        m,
        "contribution",
        domain=[d, j],
        records=data.contribution,
        description="amount that item j adds to target d",
    )

    # Variables
    choose = gp.Variable(
        m, "choose", type="binary", domain=j, description="1 if item j is chosen"
    )

    # Equations
    within_capacity = gp.Equation(
        m,
        "within_capacity",
        domain=i,
        description="the chosen items fit within resource i",
    )
    within_capacity[i] = gp.Sum(j, usage[i, j] * choose[j]) <= capacity[i]

    meet_demand = gp.Equation(
        m, "meet_demand", domain=d, description="the chosen items reach target d"
    )
    meet_demand[d] = gp.Sum(j, contribution[d, j] * choose[j]) >= demand[d]

    # Objective
    total_profit = gp.Sum(j, profit[j] * choose[j])

    return gp.Model(
        m,
        "multi_demand_knapsack",
        equations=[within_capacity, meet_demand],
        problem="MIP",
        sense="max",
        objective=total_profit,
    )


def get_chosen(model: gp.Model) -> list[int]:
    """Return the chosen items."""
    choose = model.container["choose"].records
    return choose.loc[choose["level"] > 0.5, "j"].astype(int).tolist()


def main(name: str = "mdmkp_ct1-3") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total profit {model.objective_value:g}")
    print("Chosen items:", *get_chosen(model))


if __name__ == "__main__":
    main(*sys.argv[1:])
