"""Euclidean Steiner: connect points with a short network that may add new points."""

import sys

import gamspy as gp
import numpy as np
import pandas as pd

from or_library.euclidean_steiner.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    size = len(data.points)
    if size < 3:
        raise ValueError("The model needs at least three points")
    spots = data.points[["x", "y"]].to_numpy()
    low, high = spots.min(axis=0), spots.max(axis=0)
    # All new points are inside the smallest rectangle around the given points.
    corners = np.array([low, [low[0], high[1]], [high[0], low[1]], high])
    far = [np.linalg.norm(corners - spot, axis=1).max() for spot in spots]

    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.points["point"], description="given points")
    s = gp.Set(m, "s", records=range(1, size - 1), description="new points")
    t = gp.Alias(m, "t", s)
    u = gp.Alias(m, "u", s)
    c = gp.Set(m, "c", records=["x", "y"], description="directions")

    # Parameters
    spot = gp.Parameter(
        m,
        "spot",
        domain=[i, c],
        records=data.points.melt("point"),
        description="coordinates of the given points",
    )
    farthest = gp.Parameter(
        m,
        "farthest",
        domain=i,
        records=list(zip(data.points["point"], far, strict=True)),
        description="longest possible distance from a given point to a new point",
    )
    diagonal = gp.Parameter(
        m,
        "diagonal",
        records=float(np.linalg.norm(high - low)),
        description="longest possible distance between two new points",
    )

    # Variables
    place = gp.Variable(
        m, "place", domain=[s, c], description="coordinates of the new points"
    )
    place.lo[s, "x"], place.lo[s, "y"] = low
    place.up[s, "x"], place.up[s, "y"] = high
    attach = gp.Variable(
        m,
        "attach",
        type="binary",
        domain=[i, s],
        description="1 if given point i is linked to new point s",
    )
    link = gp.Variable(
        m,
        "link",
        type="binary",
        domain=[s, t],
        description="1 if new point t is linked to an earlier new point s",
    )
    reach = gp.Variable(
        m,
        "reach",
        type="positive",
        domain=i,
        description="length of the link of a given point",
    )
    step = gp.Variable(
        m,
        "step",
        type="positive",
        domain=t,
        description="length of the link from a new point to an earlier one",
    )
    # The solver only accepts a distance if its parts are variables.
    reach_part = gp.Variable(
        m, "reach_part", domain=[i, s, c], description="part of a distance"
    )
    reach_limit = gp.Variable(
        m,
        "reach_limit",
        type="positive",
        domain=[i, s],
        description="upper limit of a distance",
    )
    step_part = gp.Variable(
        m, "step_part", domain=[s, t, c], description="part of a distance"
    )
    step_limit = gp.Variable(
        m,
        "step_limit",
        type="positive",
        domain=[s, t],
        description="upper limit of a distance",
    )

    # Equations
    attach_once = gp.Equation(
        m, "attach_once", domain=i, description="each given point has one link"
    )
    attach_once[i] = gp.Sum(s, attach[i, s]) == 1
    link_once = gp.Equation(
        m,
        "link_once",
        domain=t,
        description="each new point but the first is linked to an earlier one",
    )
    link_once[t].where[t.val > 1] = gp.Sum(s.where[s.val < t.val], link[s, t]) == 1
    three_links = gp.Equation(
        m, "three_links", domain=s, description="each new point has three links"
    )
    three_links[s] = (
        gp.Sum(i, attach[i, s])
        + gp.Sum(t.where[t.val > s.val], link[s, t])
        + gp.Sum(t.where[t.val < s.val], link[t, s])
        == 3
    )
    split_reach = gp.Equation(
        m, "split_reach", domain=[i, s, c], description="difference in one direction"
    )
    split_reach[i, s, c] = reach_part[i, s, c] == spot[i, c] - place[s, c]
    relax_reach = gp.Equation(
        m,
        "relax_reach",
        domain=[i, s],
        description="the limit only matters if the link exists",
    )
    relax_reach[i, s] = reach_limit[i, s] == reach[i] + farthest[i] * (1 - attach[i, s])
    measure_reach = gp.Equation(
        m, "measure_reach", domain=[i, s], description="distance within its limit"
    )
    measure_reach[i, s] = gp.Sum(c, gp.math.sqr(reach_part[i, s, c])) <= gp.math.sqr(
        reach_limit[i, s]
    )
    split_step = gp.Equation(
        m, "split_step", domain=[s, t, c], description="difference in one direction"
    )
    split_step[s, t, c].where[s.val < t.val] = (
        step_part[s, t, c] == place[s, c] - place[t, c]
    )
    relax_step = gp.Equation(
        m,
        "relax_step",
        domain=[s, t],
        description="the limit only matters if the link exists",
    )
    relax_step[s, t].where[s.val < t.val] = step_limit[s, t] == step[t] + diagonal * (
        1 - link[s, t]
    )
    measure_step = gp.Equation(
        m, "measure_step", domain=[s, t], description="distance within its limit"
    )
    measure_step[s, t].where[s.val < t.val] = gp.Sum(
        c, gp.math.sqr(step_part[s, t, c])
    ) <= gp.math.sqr(step_limit[s, t])
    # The next two rules leave out no network, but help the solver a lot.
    first_place = gp.Equation(
        m, "first_place", description="the first given point is linked to new point 1"
    )
    first_place[...] = attach["1", "1"] == 1
    keep_order = gp.Equation(
        m,
        "keep_order",
        domain=[s, t],
        description="new points are numbered in the order of the points before them",
    )
    keep_order[s, t].where[(t.val > 2) & (s.val < t.val)] = link[s, t] <= gp.Sum(
        u.where[(u.val <= s.val) & (u.val < t.val - 1)], link[u, t - 1]
    )

    return gp.Model(
        m,
        "steiner_tree",
        equations=m.getEquations(),
        problem="MIQCP",
        sense="min",
        objective=gp.Sum(i, reach[i]) + gp.Sum(t.where[t.val > 1], step[t]),
    )


def get_network(model: gp.Model) -> tuple[pd.DataFrame, list[tuple[str, str]]]:
    """Return the coordinates of the new points, and all links.

    In the links, i1 is given point 1 and s1 is new point 1.
    """
    places = model.container["place"].toDict()
    attach = model.container["attach"].toDict()
    link = model.container["link"].toDict()
    new = sorted({s for s, _ in places}, key=int)
    coordinates = pd.DataFrame(
        [(f"s{s}", places[s, "x"], places[s, "y"]) for s in new],
        columns=["point", "x", "y"],
    )
    links = [(f"i{i}", f"s{s}") for (i, s), value in attach.items() if value > 0.5]
    links += [(f"s{s}", f"s{t}") for (s, t), value in link.items() if value > 0.5]
    return coordinates, links


def main(name: str = "estein1-9") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum. CPLEX recognizes that the
    # distances are cones. The default solver, SBB, stops with wrong results here.
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total length {model.objective_value:.6f}")
    coordinates, links = get_network(model)
    print("New points (some can be at the same place as another point):")
    print(coordinates.round(4).to_string(index=False))
    print("Links:", ", ".join(f"{start}-{end}" for start, end in links))


if __name__ == "__main__":
    main(*sys.argv[1:])
