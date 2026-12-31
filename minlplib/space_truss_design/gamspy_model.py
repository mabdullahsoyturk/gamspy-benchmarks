"""Space truss design: choose thin bars that still carry the load."""

import sys

import gamspy as gp
import pandas as pd

from minlplib.space_truss_design.data_loader import AXES, Data, load

# With the default gap and node limit, the solver would stop early.
OPTIONS = gp.Options(relative_optimality_gap=0, node_limit=100_000)


def list_directions(data: Data) -> pd.Series:
    """Return how much longer a bar gets if one of its joints moves along an axis."""
    unit = data.bars[AXES].div(data.bars["length"], axis=0)
    ends = [
        (sign * unit).set_index(data.bars[end], append=True).stack()
        for end, sign in (("from", -1), ("to", 1))
    ]
    directions = pd.concat(ends)
    return directions[directions.index.get_level_values(1) != "ground"]


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    bars = data.bars

    # Sets
    b = gp.Set(m, "b", records=bars.index, description="bars")
    g = gp.Set(m, "g", records=sorted(bars["group"].unique()), description="groups")
    k = gp.Set(m, "k", records=range(1, len(data.sizes) + 1), description="sizes")
    j = gp.Set(
        m, "j", records=data.force.index, description="joints that aren't on the ground"
    )
    a = gp.Set(m, "a", records=AXES, description="axes")
    member = gp.Set(
        m,
        "member",
        domain=[g, b],
        records=bars.reset_index()[["group", "bar"]],
        description="bars of a group have the same size",
    )

    # Parameters
    area = gp.Parameter(
        m,
        "area",
        domain=k,
        records=list(enumerate(data.sizes, start=1)),
        description="of a bar with this size",
    )
    length = gp.Parameter(
        m, "length", domain=b, records=bars["length"], description="of a bar"
    )
    direction = gp.Parameter(
        m,
        "direction",
        domain=[b, j, a],
        records=list_directions(data),
        description="how much longer the bar gets if the joint moves",
    )
    load_force = gp.Parameter(
        m,
        "load_force",
        domain=[j, a],
        records=data.force,
        uels_on_axes=True,
        description="that pulls at a joint",
    )
    most_shift = gp.Parameter(
        m,
        "most_shift",
        domain=[j, a],
        records=data.most_shift,
        uels_on_axes=True,
        description="how far a joint may move",
    )

    # Variables
    choose = gp.Variable(
        m,
        "choose",
        type="binary",
        domain=[g, k],
        description="1 if the bars of the group have this size",
    )
    size = gp.Variable(m, "size", domain=g, description="area of the bars of a group")
    pull = gp.Variable(m, "pull", domain=b, description="force in a bar, < 0 if pushed")
    shift = gp.Variable(m, "shift", domain=[j, a], description="how a joint moves")
    size.lo[g] = min(data.sizes)
    size.up[g] = max(data.sizes)
    size.l[g] = sum(data.sizes) / len(data.sizes)
    shift.lo[j, a].where[most_shift[j, a] > 0] = -most_shift[j, a]
    shift.up[j, a].where[most_shift[j, a] > 0] = most_shift[j, a]

    # Equations
    one_size = gp.Equation(m, "one_size", domain=g, description="a group has one size")
    one_size[g] = gp.Sum(k, choose[g, k]) == 1
    set_size = gp.Equation(m, "set_size", domain=g, description="area of this size")
    set_size[g] = size[g] == gp.Sum(k, area[k] * choose[g, k])
    balance = gp.Equation(
        m, "balance", domain=[j, a], description="the bars hold the load"
    )
    balance[j, a] = gp.Sum(b, direction[b, j, a] * pull[b]) == load_force[j, a]
    stretch = gp.Equation(
        m, "stretch", domain=b, description="the force depends on the new length"
    )
    bar_size = gp.Sum(member[g, b], size[g])
    longer = gp.Sum([j, a], direction[b, j, a] * shift[j, a])
    stretch[b] = pull[b] * length[b] / data.stiffness == bar_size * longer
    most_longer = data.most_stress / data.stiffness * length[b]
    limit_pull = gp.Equation(m, "limit_pull", domain=b, description="most stress")
    limit_pull[b] = longer <= most_longer
    limit_push = gp.Equation(m, "limit_push", domain=b, description="most stress")
    limit_push[b] = -longer <= most_longer

    # Objective
    return gp.Model(
        m,
        "space_truss_design",
        equations=m.getEquations(),
        problem=gp.Problem.MIQCP,
        sense=gp.Sense.MIN,
        objective=data.density * gp.Sum(member[g, b], length[b] * size[g]),
    )


def main() -> None:
    data = load()
    model = build_model(data)
    model.solve(options=OPTIONS)

    # The solver finds local optima, so it reports an integer solution.
    if model.status not in (gp.ModelStatus.Integer, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Weight: {model.objective_value:.3f} pounds")
    print("Area of the bars, in square inches:")
    for group, size in model.container["size"].toDict().items():
        bars = data.bars.index[data.bars["group"] == group]
        print(f"group {group}: {size:.1f} for bars {', '.join(map(str, bars))}")


if __name__ == "__main__":
    main()
