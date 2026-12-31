"""Concave-cost network flow: bring goods from a source to customers at low cost."""

import sys

import gamspy as gp

from or_library.concave_cost_network_flow.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    total = int(data.demand["demand"].sum())
    ends = ["start", "end"]

    # Sets
    i = gp.Set(m, "i", records=range(1, data.source + 1), description="nodes")
    j = gp.Alias(m, "j", i)
    customer = gp.Set(
        m,
        "customer",
        domain=i,
        records=data.demand["node"],
        description="all nodes but the source",
    )
    arc = gp.Set(
        m,
        "arc",
        domain=[i, j],
        records=data.arcs[ends],
        description="connections from i to j",
    )
    level = gp.Set(
        m, "level", records=range(1, total + 1), description="possible flows on an arc"
    )

    # Parameters
    demand = gp.Parameter(
        m, "demand", domain=i, records=data.demand, description="demand of customer i"
    )
    a = gp.Parameter(m, "a", domain=[i, j], records=data.arcs[[*ends, "a"]])
    b = gp.Parameter(m, "b", domain=[i, j], records=data.arcs[[*ends, "b"]])
    c = gp.Parameter(m, "c", domain=[i, j], records=data.arcs[[*ends, "c"]])
    cost = gp.Parameter(
        m,
        "cost",
        domain=[i, j, level],
        description="cost of an arc from i to j with this flow",
    )
    cost[arc[i, j], level] = (
        -a[i, j] * gp.math.sqr(level.val) + b[i, j] * level.val + c[i, j]
    )
    choice = gp.Set(
        m,
        "choice",
        domain=[i, j, level],
        description="flows that are enough for j, and leave enough for i",
    )
    choice[arc[i, j], level] = (level.val >= demand[j]) & (
        level.val <= total - demand[i]
    )

    # Variables
    send = gp.Variable(
        m,
        "send",
        type="binary",
        domain=[i, j, level],
        description="1 if exactly this flow goes from i to j",
    )

    # Equations
    one_supplier = gp.Equation(
        m,
        "one_supplier",
        domain=j,
        description="each customer gets all of its goods from one node",
    )
    one_supplier[customer[j]] = gp.Sum(choice[i, j, level], send[i, j, level]) == 1
    keep_demand = gp.Equation(
        m,
        "keep_demand",
        domain=j,
        description="each customer keeps its demand and passes on the rest",
    )
    keep_demand[customer[j]] = (
        gp.Sum(choice[i, j, level], level.val * send[i, j, level])
        - gp.Sum(choice[j, i, level], level.val * send[j, i, level])
        == demand[j]
    )

    return gp.Model(
        m,
        "concave_flow",
        equations=[one_supplier, keep_demand],
        problem="MIP",
        sense="min",
        objective=gp.Sum(choice[i, j, level], cost[i, j, level] * send[i, j, level]),
    )


def get_flows(model: gp.Model) -> dict[tuple[int, int], int]:
    """Return the flow on each arc that is used."""
    sent = model.container["send"].toDict()
    return {
        (int(i), int(j)): int(k) for (i, j, k), value in sent.items() if value > 0.5
    }


def main(name: str = "CCNFP10g1a-1") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total cost {model.objective_value:.0f}")
    for (i, j), flow in get_flows(model).items():
        print(f"From {i} to {j}: {flow}")


if __name__ == "__main__":
    main(*sys.argv[1:])
