"""Find the cheapest way for a pipe with right angles through a plant."""

import sys

import gamspy as gp

from miplib.pipe_routing.data_loader import MOST_LEGS, Data, load

FEWEST_LEGS = 3


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    pipe, zones, obstacles = data.pipe, data.zones, data.obstacles
    radius = int(pipe["diameter"]) // 2
    corners = [("-", ""), ("+", "2")]

    # Sets
    n = gp.Set(
        m, "n", records=range(1, MOST_LEGS + 2), description="points of the pipe"
    )
    i = gp.Set(
        m,
        "i",
        domain=n,
        records=range(1, MOST_LEGS + 1),
        description="points where a leg can start, so also the legs",
    )
    a = gp.Set(m, "a", records=list(data.area), description="axes")
    s = gp.Set(m, "s", records=["-", "+"], description="signs of the direction")
    t, c = gp.Alias(m, "t", s), gp.Alias(m, "c", a)
    start = gp.Set(
        m,
        "start",
        domain=[s, a],
        records=[tuple(pipe["start_direction"])],
        description="direction of the first leg",
    )
    end = gp.Set(
        m,
        "end",
        domain=[s, a],
        records=[tuple(pipe["end_direction"])],
        description="direction of the last leg",
    )
    o = gp.Set(m, "o", records=obstacles.index.tolist(), description="obstacles")
    start_box = gp.Set(
        m,
        "start_box",
        domain=o,
        records=[pipe["start_box"]],
        description="obstacle where the pipe starts",
    )
    end_box = gp.Set(
        m,
        "end_box",
        domain=o,
        records=[pipe["end_box"]],
        description="obstacle where the pipe ends",
    )
    z = gp.Set(m, "z", records=zones.index.tolist(), description="zones for supports")

    # Parameters
    area = gp.Parameter(
        m,
        "area",
        domain=[s, a],
        records=[
            (sign, axis, limit)
            for axis, limits in data.area.items()
            for sign, limit in zip("-+", limits, strict=True)
        ],
        description="smallest and largest coordinate",
    )
    box = gp.Parameter(
        m,
        "box",
        domain=[o, s, a],
        records=[
            (name, sign, axis, row[axis + suffix])
            for name, row in obstacles.iterrows()
            for sign, suffix in corners
            for axis in data.area
        ],
        description="lower and upper corner of the obstacle",
    )
    gap = gp.Parameter(
        m,
        "gap",
        domain=o,
        records=obstacles["gap"].reset_index(),
        description="distance between the pipe and the obstacle",
    )
    zone = gp.Parameter(
        m,
        "zone",
        domain=[z, s, a],
        records=[
            (name, sign, axis, row[axis + suffix] + (radius if axis == "z" else 0))
            for name, row in zones.iterrows()
            for sign, suffix in corners
            for axis in data.area
        ],
        description="limits for a point, so that the bottom of the pipe is in the zone",
    )
    support = gp.Parameter(
        m,
        "support",
        domain=z,
        records=zones["cost"].reset_index(),
        description="cost for the support of a bend",
    )
    ends = gp.Parameter(
        m,
        "ends",
        domain=[n, a],
        records=[
            (point, axis, pipe[f"{name}_{axis}"])
            for point, name in [(1, "start"), (MOST_LEGS + 1, "end")]
            for axis in data.area
        ],
        description="start and end of the pipe",
    )

    # Variables
    x = gp.Variable(m, "x", domain=[n, a], description="coordinates of the point")
    x.lo[n, a] = area["-", a]
    x.up[n, a] = area["+", a]
    x.fx[n, a].where[n.first | n.last] = ends[n, a]
    go = gp.Variable(
        m,
        "go",
        type="binary",
        domain=[n, s, a],
        description="1 if the leg exists and has this direction",
    )
    go.fx["1", s, a] = gp.Number(1).where[start[s, a]]
    go.fx[n, s, a].where[n.last] = 0
    length = gp.Variable(
        m,
        "length",
        type="positive",
        domain=[n, s, a],
        description="length of the leg in this direction",
    )
    beside = gp.Variable(
        m,
        "beside",
        type="binary",
        domain=[n, o, s, a],
        description="1 if the leg is on this side of the obstacle",
    )
    inside = gp.Variable(
        m,
        "inside",
        type="binary",
        domain=[n, z],
        description="1 if the bend at this point has its support in the zone",
    )

    # Equations
    exists = gp.Sum([t, c], go[n, t, c])
    next_exists = gp.Sum([t, c], go[n.lead(1), t, c])
    chain = gp.Equation(
        m, "chain", domain=[n, a], description="a leg connects two points"
    )
    chain[i[n], a] = x[n.lead(1), a] == x[n, a] + length[n, "+", a] - length[n, "-", a]
    one_way = gp.Equation(m, "one_way", domain=n, description="one direction for a leg")
    one_way[i[n]] = exists <= 1
    enough_legs = gp.Equation(m, "enough_legs", domain=n, description="fewest legs")
    enough_legs[i[n]].where[n.ord <= FEWEST_LEGS] = exists >= 1
    in_order = gp.Equation(
        m, "in_order", domain=n, description="no leg after a missing one"
    )
    in_order[i[n]] = next_exists <= exists
    turn = gp.Equation(m, "turn", domain=[n, a], description="right angle at each bend")
    turn[i[n], a] = gp.Sum(s, go[n, s, a] + go[n.lead(1), s, a]) <= 1
    last_way = gp.Equation(
        m, "last_way", domain=[n, s, a], description="direction of the last leg"
    )
    last_way[i[n], end[s, a]] = go[n, s, a] >= exists - next_exists

    shortest = gp.Equation(
        m, "shortest", domain=[n, s, a], description="shortest length of a leg"
    )
    shortest[i[n], s, a] = length[n, s, a] >= int(pipe["shortest"]) * go[n, s, a]
    longest = gp.Equation(
        m, "longest", domain=[n, s, a], description="longest length of a leg"
    )
    longest[i[n], s, a] = length[n, s, a] <= (area["+", a] - area["-", a]) * go[n, s, a]
    start_length = gp.Equation(
        m, "start_length", domain=[s, a], description="longest length of the first leg"
    )
    start_length[start[s, a]] = length["1", s, a] <= int(pipe["longest_end"])
    start_shortest = gp.Equation(
        m,
        "start_shortest",
        domain=[s, a],
        description="shortest length of the first leg",
    )
    start_shortest[start[s, a]] = length["1", s, a] >= int(pipe["shortest_end"])
    end_shortest = gp.Equation(
        m,
        "end_shortest",
        domain=[n, s, a],
        description="shortest length of the last leg",
    )
    end_shortest[i[n], end[s, a]] = length[n, s, a] >= int(pipe["shortest_end"]) * (
        exists - next_exists
    )
    end_length = gp.Equation(
        m, "end_length", domain=[n, s, a], description="longest length of the last leg"
    )
    end_length[i[n], end[s, a]] = length[n, s, a] <= int(pipe["longest_end"]) + (
        area["+", a] - area["-", a]
    ) * (1 - exists + next_exists)

    # The pipe has a radius, and needs some distance.
    space = radius + gap[o]
    below = gp.Equation(
        m, "below", domain=[n, o, a], description="the leg ends before the obstacle"
    )
    below[i[n], o, a] = x[n, a] + length[n, "+", a] + space <= box[o, "-", a] + (
        area["+", a] + space - box[o, "-", a]
    ) * (1 - beside[n, o, "-", a])
    above = gp.Equation(
        m, "above", domain=[n, o, a], description="the leg starts after the obstacle"
    )
    above[i[n], o, a] = x[n, a] - length[n, "-", a] - space >= box[o, "+", a] - (
        box[o, "+", a] + space - area["-", a]
    ) * (1 - beside[n, o, "+", a])
    no_crash = gp.Equation(
        m, "no_crash", domain=[n, o], description="the leg passes the obstacle"
    )
    no_crash[i[n], o].where[~(n.first & start_box[o])] = (
        gp.Sum([s, a], beside[n, o, s, a])
        >= exists.where[~end_box[o]] + next_exists.where[end_box[o]]
    )

    one_zone = gp.Equation(
        m, "one_zone", domain=n, description="each bend has its support in a zone"
    )
    one_zone[i[n]].where[n.ord > 1] = gp.Sum(z, inside[n, z]) == exists
    from_zone = gp.Equation(
        m, "from_zone", domain=[n, a], description="lower limits of the zone"
    )
    from_zone[i[n], a].where[n.ord > 1] = x[n, a] >= gp.Sum(
        z, zone[z, "-", a] * inside[n, z]
    ) + area["-", a] * (1 - exists)
    to_zone = gp.Equation(
        m, "to_zone", domain=[n, a], description="upper limits of the zone"
    )
    to_zone[i[n], a].where[n.ord > 1] = x[n, a] <= gp.Sum(
        z, zone[z, "+", a] * inside[n, z]
    ) + area["+", a] * (1 - exists)

    return gp.Model(
        m,
        "pipe_routing",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=int(pipe["unit_cost"]) * gp.Sum([i[n], s, a], length[n, s, a])
        + int(pipe["bend_cost"])
        * gp.Sum(gp.Domain(n, s, a).where[i[n] & (n.ord > 1)], go[n, s, a])
        + gp.Sum(gp.Domain(n, z).where[i[n] & (n.ord > 1)], support[z] * inside[n, z]),
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The best value is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def get_points(model: gp.Model) -> list[tuple[int, ...]]:
    """Return the points of the pipe from the start to the end."""
    x, go = (model.container[name].toDense() for name in ("x", "go"))
    legs = round(go.sum())
    return [tuple(point) for point in x[: legs + 1].round().astype(int).tolist()]


def main(number: str = "3") -> None:
    model = build_model(load(number))
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Cost: {model.objective_value:.0f}")
    print(f"Lower bound: {model.objective_estimation:.1f}")
    print("Points of the pipe:")
    for point in get_points(model):
        print(f"  {point}")


if __name__ == "__main__":
    main(*sys.argv[1:])
