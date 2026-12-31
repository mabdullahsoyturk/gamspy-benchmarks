"""Find the fewest toll booths that make drivers use the best roads for everybody."""

import sys

import gamspy as gp

from miplib.toll_booths.data_loader import Data, load

# Smaller flows are errors of rounding.
MIN_FLOW = 0.001


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    flow = data.flow[data.flow > MIN_FLOW]
    nodes = dict.fromkeys(node for road in data.delay.index for node in road)

    # Sets
    i = gp.Set(m, "i", records=list(nodes), description="nodes")
    j = gp.Alias(m, "j", i)
    a = gp.Set(
        m, "a", domain=[i, j], records=data.delay.index.tolist(), description="roads"
    )
    k = gp.Set(
        m,
        "k",
        records=data.flow.index.unique("group").tolist(),
        description="groups of drivers",
    )
    used = gp.Set(
        m,
        "used",
        domain=[k, i, j],
        records=flow.index.tolist(),
        description="roads that the group uses in the best traffic",
    )

    # Parameters
    delay = gp.Parameter(
        m,
        "delay",
        domain=[i, j],
        records=data.delay.reset_index(),
        description="travel time in the best traffic",
    )
    tolerance = gp.Parameter(
        m,
        "tolerance",
        domain=[k, i, j],
        records=data.tolerance[data.tolerance > 0].reset_index(),
        description="extra cost that drivers accept",
    )

    # Variables
    booth = gp.Variable(
        m,
        "booth",
        type="binary",
        domain=[i, j],
        description="1 if the road has a toll booth",
    )
    toll = gp.Variable(
        m, "toll", type="positive", domain=[i, j], description="toll on the road"
    )
    cost = gp.Variable(
        m, "cost", domain=[k, i], description="lowest cost for the group to the node"
    )

    # Equations
    cheapest = gp.Equation(
        m, "cheapest", domain=[k, i, j], description="no road makes the node cheaper"
    )
    cheapest[k, a[i, j]].where[~used[k, i, j] | (tolerance[k, i, j] > 0)] = (
        cost[k, j] <= cost[k, i] + delay[i, j] + toll[i, j]
    )
    on_path = gp.Equation(
        m, "on_path", domain=[k, i, j], description="used roads are on cheapest paths"
    )
    on_path[used[k, i, j]].where[tolerance[k, i, j] == 0] = (
        cost[k, j] == cost[k, i] + delay[i, j] + toll[i, j]
    )
    near_path = gp.Equation(
        m, "near_path", domain=[k, i, j], description="the same, with a tolerance"
    )
    near_path[used[k, i, j]].where[tolerance[k, i, j] > 0] = (
        cost[k, j] >= cost[k, i] + delay[i, j] + toll[i, j] - tolerance[k, i, j]
    )
    need_booth = gp.Equation(
        m, "need_booth", domain=[i, j], description="only a booth has a toll"
    )
    need_booth[a[i, j]] = toll[i, j] <= data.highest_toll * booth[i, j]

    return gp.Model(
        m,
        "toll_booths",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(a[i, j], booth[i, j]),
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The best value is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def main(name: str = "siouxfalls") -> None:
    model = build_model(load(name))
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    m = model.container
    print(f"Toll booths: {model.objective_value:.0f}")
    print(f"Lower bound: {model.objective_estimation:.1f}")
    booth, toll = m["booth"].records, m["toll"].records
    for start, end, value in toll[booth["level"] > 0.5].iloc[:, :3].to_numpy():
        print(f"  from {start} to {end}: {value:.4f}")


if __name__ == "__main__":
    main(*sys.argv[1:])
