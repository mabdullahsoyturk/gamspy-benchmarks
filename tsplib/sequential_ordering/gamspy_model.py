"""Sequential ordering: find the cheapest path if some nodes must be before others."""

import sys

import gamspy as gp

from tsplib.sequential_ordering.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    first, last = data.nodes[0], data.nodes[-1]

    # Sets
    i = gp.Set(m, "i", records=data.nodes, description="nodes")
    j = gp.Alias(m, "j", alias_with=i)
    k = gp.Alias(m, "k", alias_with=i)
    steps = gp.Set(
        m,
        "steps",
        domain=[i, j],
        records=data.steps[["from", "to"]],
        description="steps that can be a part of the path",
    )
    fixed = gp.Set(
        m,
        "fixed",
        domain=[i, j],
        records=data.before,
        description="node i must be visited before node j",
    )

    # Parameters
    cost = gp.Parameter(
        m, "cost", domain=[i, j], records=data.steps, description="cost of a step"
    )

    # Variables
    go = gp.Variable(
        m,
        "go",
        type="binary",
        domain=[i, j],
        description="1 if the path goes directly from node i to node j",
    )
    before = gp.Variable(
        m,
        "before",
        type="binary",
        domain=[i, j],
        description="1 if node i is visited before node j",
    )
    before.fx[fixed] = 1
    before.fx[i, j].where[fixed[j, i]] = 0

    # Equations
    leave = gp.Equation(
        m, "leave", domain=i, description="leave every node except the last one"
    )
    leave[i].where[i.val != last] = gp.Sum(steps[i, j], go[i, j]) == 1

    enter = gp.Equation(
        m, "enter", domain=j, description="enter every node except the first one"
    )
    enter[j].where[j.val != first] = gp.Sum(steps[i, j], go[i, j]) == 1

    # The rules are only needed for pairs whose order isn't fixed by the data.
    any_order = gp.Set(
        m,
        "any_order",
        domain=[i, j],
        description="pairs of nodes in any of the two orders",
    )
    any_order[i, j].where[(i.val != j.val) & ~fixed[i, j] & ~fixed[j, i]] = True

    one_order = gp.Equation(
        m,
        "one_order",
        domain=[i, j],
        description="one of two nodes is before the other",
    )
    one_order[any_order[i, j]].where[i.val < j.val] = before[i, j] + before[j, i] == 1

    follow = gp.Equation(
        m, "follow", domain=[i, j], description="a step goes to a later node"
    )
    follow[steps[i, j]].where[any_order[i, j]] = go[i, j] <= before[i, j]

    no_circle = gp.Equation(
        m,
        "no_circle",
        domain=[i, j, k],
        description="three nodes can't each be before the next one in a circle",
    )
    different = (i.val != j.val) & (j.val != k.val) & (i.val != k.val)
    # If the data says that one of the three is 0, the rule always holds. For the first
    # one, this is only true if there is no step from j to i.
    holds = (fixed[j, i] & ~steps[j, i]) | fixed[k, j] | fixed[i, k]
    no_circle[i, j, k].where[different & ~holds] = (
        before[i, j] + go[j, i].where[steps[j, i]] + before[j, k] + before[k, i] <= 2
    )

    return gp.Model(
        m,
        "sequential_ordering",
        equations=m.getEquations(),
        problem="MIP",
        sense="min",
        objective=gp.Sum(steps[i, j], cost[i, j] * go[i, j]),
    )


def get_path(model: gp.Model, data: Data) -> list[int]:
    """Return the nodes in the order of the solution."""
    go = model.container["go"].toDict()
    following = {int(i): int(j) for (i, j), value in go.items() if value > 0.5}
    path = [data.nodes[0]]
    while path[-1] in following:
        path.append(following[path[-1]])
    return path


def main(name: str = "example") -> None:
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: path length {model.objective_value:g}")
    print(f"Path: {' '.join(map(str, get_path(model, data)))}")


if __name__ == "__main__":
    main(*sys.argv[1:])
