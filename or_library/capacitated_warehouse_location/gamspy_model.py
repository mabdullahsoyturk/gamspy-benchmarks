"""Capacitated warehouse location: choose warehouses with limited capacity."""

import sys

import gamspy as gp

from common.warehouse_location import Instance
from or_library.capacitated_warehouse_location.data_loader import load


def build_model(data: Instance) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(
        m, "i", records=data.warehouses["warehouse"], description="possible warehouses"
    )
    j = gp.Set(m, "j", records=data.customers["customer"], description="customers")

    # Parameters
    fixed_cost = gp.Parameter(
        m,
        "fixed_cost",
        domain=i,
        records=data.warehouses[["warehouse", "fixed_cost"]],
        description="cost of using warehouse i",
    )
    demand = gp.Parameter(m, "demand", domain=j, records=data.customers)
    capacity = gp.Parameter(
        m, "capacity", domain=i, records=data.warehouses[["warehouse", "capacity"]]
    )
    cost = gp.Parameter(
        m,
        "cost",
        domain=[j, i],
        records=data.costs,
        description="cost of supplying all demand of customer j from warehouse i",
    )

    # Variables
    use = gp.Variable(
        m, "use", type="binary", domain=i, description="1 if warehouse i is used"
    )
    supply = gp.Variable(
        m,
        "supply",
        type="positive",
        domain=[j, i],
        description="share of the demand of customer j that comes from warehouse i",
    )

    # Equations
    meet_demand = gp.Equation(
        m, "meet_demand", domain=j, description="each customer gets all of its demand"
    )
    meet_demand[j] = gp.Sum(i, supply[j, i]) == 1
    limit_supply = gp.Equation(
        m,
        "limit_supply",
        domain=i,
        description="a warehouse supplies at most its capacity, or nothing if not used",
    )
    limit_supply[i] = gp.Sum(j, demand[j] * supply[j, i]) <= capacity[i] * use[i]
    only_used = gp.Equation(
        m,
        "only_used",
        domain=[j, i],
        description="customers are only supplied from warehouses that are used",
    )
    only_used[j, i] = supply[j, i] <= use[i]

    # Objective
    total_cost = gp.Sum(i, fixed_cost[i] * use[i]) + gp.Sum(
        (j, i), cost[j, i] * supply[j, i]
    )

    return gp.Model(
        m,
        "capacitated_warehouse_location",
        equations=[meet_demand, limit_supply, only_used],
        problem="MIP",
        sense="min",
        objective=total_cost,
    )


def main(name: str = "cap41") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    use = model.container["use"].records
    used = use.loc[use["level"] > 0.5, "i"]
    print(f"{name}: total cost {model.objective_value:.3f}")
    print(f"Warehouses used: {', '.join(used)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
