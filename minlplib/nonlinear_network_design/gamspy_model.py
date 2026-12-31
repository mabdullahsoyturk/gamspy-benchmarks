"""Decide which arcs of a network to open, and the flow on them, at the least cost."""

import sys

import gamspy as gp

from minlplib.nonlinear_network_design.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.supply.index, description="nodes")
    a = gp.Set(m, "a", records=data.arcs.index, description="arcs")
    leaves = gp.Set(
        m,
        "leaves",
        domain=[a, i],
        records=data.arcs["start"].reset_index(),
        description="arc a starts at node i",
    )
    enters = gp.Set(
        m,
        "enters",
        domain=[a, i],
        records=data.arcs["end"].reset_index(),
        description="arc a ends at node i",
    )

    # Parameters
    supply = gp.Parameter(
        m,
        "supply",
        domain=i,
        records=data.supply.reset_index(),
        description="of a node, negative for a demand",
    )
    capacity, unit_cost, fixed_cost, square_cost = (
        gp.Parameter(
            m,
            name,
            domain=a,
            records=data.arcs[name].reset_index(),
            description=description,
        )
        for name, description in {
            "capacity": "largest flow",
            "unit_cost": "for each unit of flow",
            "fixed_cost": "for an open arc",
            "square_cost": "for the square of the flow",
        }.items()
    )

    # Variables
    use = gp.Variable(m, "use", type="binary", domain=a, description="arc is open")
    flow = gp.Variable(m, "flow", type="positive", domain=a, description="on the arc")
    square = gp.Variable(
        m, "square", type="positive", domain=a, description="of the flow"
    )

    # Equations
    balance = gp.Equation(m, "balance", domain=i, description="flow of each node")
    balance[i] = (
        gp.Sum(leaves[a, i], flow[a]) - gp.Sum(enters[a, i], flow[a]) == supply[i]
    )
    fits = gp.Equation(m, "fits", domain=a, description="only open arcs have a flow")
    fits[a] = flow[a] <= capacity[a] * use[a]
    bound_square = gp.Equation(m, "bound_square", domain=a, description="with the flow")
    bound_square[a] = gp.math.sqr(flow[a]) <= square[a] * use[a]

    # Objective
    return gp.Model(
        m,
        "nonlinear_network_design",
        equations=m.getEquations(),
        problem=gp.Problem.MIQCP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(
            a,
            fixed_cost[a] * use[a]
            + unit_cost[a] * flow[a]
            + square_cost[a] * square[a],
        ),
    )


def solve(model: gp.Model) -> None:
    options = gp.Options(relative_optimality_gap=1e-4, time_limit=600)
    model.solve(solver="CPLEX", options=options)


def main() -> None:
    model = build_model(load(*sys.argv[1:2]))
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    bound = model.objective_estimation
    print(f"Cost: {model.objective_value:,.2f}, bound {bound:,.2f}")
    m = model.container
    use, flow = m["use"].toDict(), m["flow"].toDict()
    ends = dict(m["enters"].toList())
    print("Open arcs:")
    for arc, start in m["leaves"].toList():
        if use[arc] > 0.5:
            print(f"{start} to {ends[arc]}: {flow[arc]:.2f}")


if __name__ == "__main__":
    main()
