"""Capacitated minimal spanning tree: connect all places to a center at low cost."""

import math
import sys

import gamspy as gp

from or_library.capacitated_minimal_spanning_tree.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.places["place"], description="places")
    j = gp.Alias(m, "j", i)
    customer = gp.Set(m, "customer", domain=i, description="all places but the center")
    customer[i] = i.val > 0

    # Parameters
    demand = gp.Parameter(
        m, "demand", domain=i, records=data.places, description="demand of place i"
    )
    cost = gp.Parameter(
        m,
        "cost",
        domain=[i, j],
        records=data.costs,
        description="cost of a connection between i and j",
    )

    link = gp.Set(
        m, "link", domain=[i, j], description="connections from i to j that can be used"
    )
    link["0", customer[j]] = True
    # If the connection to the center doesn't cost more, then j can use that instead.
    link[i, j].where[customer[i] & customer[j] & (i.val != j.val)] = (
        cost[i, j] < cost["0", j]
    ) & (demand[i] + demand[j] <= data.capacity)

    # Variables
    use = gp.Variable(
        m,
        "use",
        type="binary",
        domain=[i, j],
        description="1 if j is connected to the center through i",
    )
    flow = gp.Variable(
        m,
        "flow",
        type="positive",
        domain=[i, j],
        description="flow of goods from i to j",
    )

    # Equations
    connect = gp.Equation(
        m,
        "connect",
        domain=j,
        description="each customer gets its goods from one place",
    )
    connect[customer[j]] = gp.Sum(link[i, j], use[i, j]) == 1
    keep_demand = gp.Equation(
        m,
        "keep_demand",
        domain=j,
        description="each customer keeps its demand and passes on the rest",
    )
    keep_demand[customer[j]] = (
        gp.Sum(link[i, j], flow[i, j]) - gp.Sum(link[j, i], flow[j, i]) == demand[j]
    )
    limit_flow = gp.Equation(
        m, "limit_flow", domain=[i, j], description="i keeps its demand before j"
    )
    limit_flow[link[i, j]] = flow[i, j] <= (data.capacity - demand[i]) * use[i, j]
    # The next two follow from the others, but they help the solver.
    need_flow = gp.Equation(
        m, "need_flow", domain=[i, j], description="j needs at least its own demand"
    )
    need_flow[link[i, j]] = flow[i, j] >= demand[j] * use[i, j]
    count_branches = gp.Equation(
        m, "count_branches", description="enough branches for the total demand"
    )
    branches = math.ceil(data.places["demand"].sum() / data.capacity)
    count_branches[...] = gp.Sum(link["0", j], use["0", j]) >= branches

    return gp.Model(
        m,
        "capacitated_tree",
        equations=[connect, keep_demand, limit_flow, need_flow, count_branches],
        problem="MIP",
        sense="min",
        objective=gp.Sum(link[i, j], cost[i, j] * use[i, j]),
    )


def get_links(model: gp.Model) -> list[tuple[int, int]]:
    """Return the connections, each in the direction away from the center."""
    used = model.container["use"].toDict()
    return [(int(i), int(j)) for (i, j), value in used.items() if value > 0.5]


def main(name: str = "tc40-1-10") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total cost {model.objective_value:.0f}")
    print("Connections:", ", ".join(f"{i}-{j}" for i, j in get_links(model)))


if __name__ == "__main__":
    main(*sys.argv[1:])
