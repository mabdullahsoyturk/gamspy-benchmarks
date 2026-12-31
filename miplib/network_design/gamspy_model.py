"""Choose capacities for the links of a network, and send all demands through it."""

import sys

import gamspy as gp

from miplib.network_design.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    links, modules = data.links, data.modules
    demands = data.demands.groupby(["from", "to"], as_index=False).sum()

    # Sets
    i = gp.Set(m, "i", records=data.nodes, description="nodes")
    j, s = gp.Alias(m, "j", i), gp.Alias(m, "s", i)
    e = gp.Set(m, "e", records=links["link"], description="links")
    k = gp.Set(
        m, "k", records=modules["module"].unique(), description="kinds of modules"
    )
    both = [links[["link", "from", "to"]], links[["link", "to", "from"]]]
    a = gp.Set(
        m,
        "a",
        domain=[e, i, j],
        records=[row for part in both for row in part.to_numpy().tolist()],
        description="directions of the link",
    )
    can = gp.Set(
        m,
        "can",
        domain=[e, k],
        records=modules[["link", "module"]],
        description="modules for the link",
    )
    source = gp.Set(
        m,
        "source",
        domain=s,
        records=demands["from"].unique(),
        description="nodes that send something",
    )

    # Parameters
    demand = gp.Parameter(
        m, "demand", domain=[s, i], records=demands, description="demand from s to i"
    )
    routing = gp.Parameter(
        m,
        "routing",
        domain=e,
        records=links[["link", "routing"]],
        description="cost for each unit of flow",
    )
    capacity = gp.Parameter(
        m,
        "capacity",
        domain=[e, k],
        records=modules[["link", "module", "capacity"]],
        description="capacity of the module",
    )
    cost = gp.Parameter(
        m,
        "cost",
        domain=[e, k],
        records=modules[["link", "module", "cost"]],
        description="cost of the module",
    )

    # Variables
    flow = gp.Variable(
        m,
        "flow",
        type="positive",
        domain=[s, e, i, j],
        description="flow that comes from s, on the link from i to j",
    )
    install = gp.Variable(
        m,
        "install",
        type="integer",
        domain=[e, k],
        description="number of modules on the link",
    )
    if data.only_one:
        install.up[e, k] = 1

    # Equations
    balance = gp.Equation(
        m, "balance", domain=[s, i], description="the node gets its demand"
    )
    balance[source[s], i].where[s.ord != i.ord] = (
        gp.Sum(a[e, j, i], flow[s, e, j, i]) - gp.Sum(a[e, i, j], flow[s, e, i, j])
        == demand[s, i]
    )
    enough = gp.Equation(m, "enough", domain=e, description="capacity of the link")
    enough[e] = gp.Sum(
        gp.Domain(s, i, j).where[source[s] & a[e, i, j]], flow[s, e, i, j]
    ) <= gp.Sum(can[e, k], capacity[e, k] * install[e, k])
    equations = [balance, enough]
    if data.only_one:
        one_module = gp.Equation(m, "one_module", domain=e, description="one module")
        one_module[e] = gp.Sum(can[e, k], install[e, k]) <= 1
        equations.append(one_module)

    return gp.Model(
        m,
        "network_design",
        equations=equations,
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(can[e, k], cost[e, k] * install[e, k])
        + gp.Sum(
            gp.Domain(s, e, i, j).where[source[s] & a[e, i, j]],
            routing[e] * flow[s, e, i, j],
        ),
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    options = gp.Options(relative_optimality_gap=1e-6, time_limit=time_limit)
    model.solve(solver="CPLEX", options=options)


def main(name: str = "pdh-UUM") -> None:
    model = build_model(load(name))
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Cost: {model.objective_value:,.2f}")
    print(f"Lower bound: {model.objective_estimation:,.2f}")
    install = model.container["install"].records
    print("Modules:")
    for link, module, number in install[install["level"] > 0.5].iloc[:, :3].to_numpy():
        print(f"  {link}: {number:.0f} of {module}")


if __name__ == "__main__":
    main(*sys.argv[1:])
