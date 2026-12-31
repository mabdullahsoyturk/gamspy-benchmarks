"""Flow in a channel: find a flow that solves a differential equation."""

import sys

import gamspy as gp

from cops.flow_in_a_channel.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    # Interval i lasts from grid point i to grid point i + 1.
    i = gp.Set(m, "i", records=range(data.intervals + 1), description="grid points")
    c = gp.Set(
        m, "c", records=data.grid.to_end["point"], description="collocation points"
    )
    d = gp.Alias(m, "d", alias_with=c)
    n = gp.Set(
        m, "n", records=range(4), description="the potential and its first derivatives"
    )

    # Parameters
    position = gp.Parameter(
        m,
        "position",
        domain=i,
        records=[(p, p * data.grid.width) for p in range(data.intervals + 1)],
        description="position of grid point i",
    )
    to_point = gp.Parameter(
        m,
        "to_point",
        domain=[c, d],
        records=data.grid.to_point,
        description="weight of the slope at d in the increase up to c",
    )
    to_end = gp.Parameter(
        m,
        "to_end",
        domain=c,
        records=data.grid.to_end,
        description="weight of the slope at c in the increase over the interval",
    )

    # Variables
    flow = gp.Variable(
        m,
        "flow",
        domain=[i, n],
        description="derivative n of the potential at grid point i",
    )
    slope = gp.Variable(
        m,
        "slope",
        domain=[i, c, n],
        description="slope of derivative n at point c of interval i",
    )
    flow.fx[i, "0"].where[i.first] = 0
    flow.fx[i, "1"].where[i.first] = 0
    flow.fx[i, "0"].where[i.last] = 1
    flow.fx[i, "1"].where[i.last] = 0

    # The solver starts from 3 t^2 - 2 t^3, which solves the problem for a Reynolds
    # number of 0.
    flow.l[i, "0"] = position[i] ** 2 * (3 - 2 * position[i])
    flow.l[i, "1"] = 6 * position[i] * (1 - position[i])
    flow.l[i, "2"] = 6 * (1 - 2 * position[i])
    flow.l[i, "3"] = -12

    # Equations
    def inside(derivative):
        """The given derivative of the potential, at point c of interval i."""
        return flow[i, derivative] + gp.Sum(d, to_point[c, d] * slope[i, d, derivative])

    derive = gp.Equation(
        m,
        "derive",
        domain=[i, c, n],
        description="the slope of a derivative is the next derivative",
    )
    derive[i, c, n].where[~i.last & ~n.last] = slope[i, c, n] == inside(n + 1)

    balance = gp.Equation(
        m,
        "balance",
        domain=[i, c],
        description="the flow solves the differential equation",
    )
    balance[i, c].where[~i.last] = slope[i, c, "3"] == data.reynolds * (
        inside("1") * inside("2") - inside("0") * inside("3")
    )

    connect = gp.Equation(
        m,
        "connect",
        domain=[i, n],
        description="an interval starts with the values at the end of the last one",
    )
    connect[i, n].where[~i.last] = flow[i + 1, n] == flow[i, n] + gp.Sum(
        c, to_end[c] * slope[i, c, n]
    )

    # There are as many equations as unknown variables, and nothing to optimize. This is
    # a constrained nonlinear system (CNS).
    return gp.Model(
        m,
        "flow_in_a_channel",
        equations=[derive, balance, connect],
        problem="CNS",
        sense="feasibility",
    )


def main(intervals: str = "40", reynolds: str = "10") -> None:
    model = build_model(load(intervals, reynolds))
    model.solve()
    if model.status not in (gp.ModelStatus.Solved, gp.ModelStatus.SolvedUnique):
        sys.exit(f"No solution found for {intervals} intervals: {model.status.name}")

    print(f"{intervals} intervals, Reynolds number {reynolds}:")
    flow = model.container["flow"].toDense()
    for step in range(0, 11, 2):
        point = step * int(intervals) // 10
        value, velocity = flow[point][:2]
        place = f"Position {point / int(intervals):.3g}"
        print(f"{place}: potential {value:.6f}, velocity {velocity:.6f}")


if __name__ == "__main__":
    main(*sys.argv[1:])
