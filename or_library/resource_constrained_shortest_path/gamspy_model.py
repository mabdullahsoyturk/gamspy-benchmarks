"""Resource-constrained shortest path: find a cheap path that respects all limits."""

import sys

import gamspy as gp

from or_library.resource_constrained_shortest_path.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=range(1, data.nodes + 1), description="nodes")
    j = gp.Alias(m, "j", i)
    arc = gp.Set(
        m,
        "arc",
        domain=[i, j],
        records=data.arcs[["start", "end"]],
        description="connections from i to j",
    )
    r = gp.Set(m, "r", records=data.limits["resource"], description="resources")

    # Parameters
    cost = gp.Parameter(
        m,
        "cost",
        domain=[i, j],
        records=data.arcs,
        description="cost of the arc from i to j",
    )
    need = gp.Parameter(
        m,
        "need",
        domain=[i, j, r],
        records=data.needs,
        description="amount of resource r that the arc from i to j uses",
    )
    limit = gp.Parameter(
        m,
        "limit",
        domain=r,
        records=data.limits,
        description="amount of resource r that the path can use",
    )
    balance = gp.Parameter(
        m, "balance", domain=i, description="1 at the start, -1 at the end, 0 between"
    )
    balance["1"] = 1
    balance[str(data.nodes)] = -1

    # Variables
    use = gp.Variable(
        m,
        "use",
        type="binary",
        domain=[i, j],
        description="1 if the path goes from i to j",
    )

    # Equations
    follow_path = gp.Equation(
        m,
        "follow_path",
        domain=i,
        description="the path leaves each node that it enters, but not the last one",
    )
    follow_path[i] = (
        gp.Sum(arc[i, j], use[i, j]) - gp.Sum(arc[j, i], use[j, i]) == balance[i]
    )
    respect_limit = gp.Equation(
        m, "respect_limit", domain=r, description="limited use of each resource"
    )
    respect_limit[r] = gp.Sum(arc[i, j], need[i, j, r] * use[i, j]) <= limit[r]

    return gp.Model(
        m,
        "constrained_path",
        equations=[follow_path, respect_limit],
        problem="MIP",
        sense="min",
        objective=gp.Sum(arc[i, j], cost[i, j] * use[i, j]),
    )


def get_path(model: gp.Model) -> list[int]:
    """Return the nodes on the path, in order.

    This needs a path without circles, so each circle must have a positive cost.
    """
    used = model.container["use"].toDict()
    following = {int(i): int(j) for (i, j), value in used.items() if value > 0.5}
    path = [1]
    while path[-1] in following:
        path.append(following[path[-1]])
    return path


def main(name: str = "rcsp1") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total cost {model.objective_value:.0f}")
    print("Path:", ", ".join(map(str, get_path(model))))


if __name__ == "__main__":
    main(*sys.argv[1:])
