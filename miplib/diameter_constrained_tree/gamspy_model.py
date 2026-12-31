"""Find the cheapest spanning tree in which no path has too many edges."""

import sys

import gamspy as gp

from miplib.diameter_constrained_tree.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    vertices = sorted({*data.edges["one"], *data.edges["two"]})
    odd = data.diameter % 2

    # Sets
    i = gp.Set(m, "i", records=vertices, description="vertices")
    j = gp.Alias(m, "j", alias_with=i)
    k = gp.Alias(m, "k", alias_with=i)
    d = gp.Set(
        m,
        "d",
        records=range(data.diameter // 2 + 1),
        description="depths, with 0 for the center",
    )

    # Parameters
    cost = gp.Parameter(
        m, "cost", domain=[i, j], records=data.edges, description="cost of an edge"
    )
    edge = gp.Set(
        m,
        "edge",
        domain=[i, j],
        records=data.edges[["one", "two"]],
        description="edges",
    )
    arc = gp.Set(m, "arc", domain=[i, j], description="both directions of an edge")
    arc[i, j] = edge[i, j] | edge[j, i]

    # Variables
    depth = gp.Variable(
        m,
        "depth",
        type="binary",
        domain=[i, d],
        description="1 if the vertex has this depth",
    )
    parent = gp.Variable(
        m,
        "parent",
        type="binary",
        domain=[i, j, d],
        description="1 if vertex j has this depth and is below vertex i",
    )
    middle = gp.Variable(
        m,
        "middle",
        type="binary",
        domain=[i, j],
        description="1 if this edge is the center",
    )

    # Equations
    one_depth = gp.Equation(m, "one_depth", domain=i, description="one depth")
    one_depth[i] = gp.Sum(d, depth[i, d]) == 1
    one_parent = gp.Equation(
        m, "one_parent", domain=[j, d], description="one vertex is above, one level up"
    )
    one_parent[j, d].where[d.val > 0] = (
        gp.Sum(arc[i, j], parent[i, j, d]) == depth[j, d]
    )
    level = gp.Equation(
        m, "level", domain=[i, j, d], description="depth of the vertex above"
    )
    level[arc[i, j], d].where[d.val > 0] = parent[i, j, d] <= depth[i, d.lag(1)]
    center = gp.Equation(
        m, "center", description="the center is a vertex, or two for an odd diameter"
    )
    center[...] = gp.Sum(i, depth[i, "0"]) == 1 + odd
    equations = [one_depth, one_parent, level, center]
    total = gp.Sum(
        gp.Domain(i, j, d).where[arc[i, j] & (d.val > 0)],
        (cost[i, j] + cost[j, i]) * parent[i, j, d],
    )
    if odd:
        one_middle = gp.Equation(m, "one_middle", description="one edge is the center")
        one_middle[...] = gp.Sum(edge[i, j], middle[i, j]) == 1
        ends = gp.Equation(m, "ends", domain=k, description="its ends are the center")
        ends[k] = (
            gp.Sum(edge[k, j], middle[k, j]) + gp.Sum(edge[i, k], middle[i, k])
            == depth[k, "0"]
        )
        equations += [one_middle, ends]
        total = total + gp.Sum(edge[i, j], cost[i, j] * middle[i, j])

    return gp.Model(
        m,
        "diameter_constrained_tree",
        equations=equations,
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=total,
    )


def solve(model: gp.Model) -> None:
    # All costs are integers, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=3600
    )
    model.solve(solver="CPLEX", options=options)


def get_edges(model: gp.Model) -> list[tuple[str, str]]:
    """Return the edges of the tree, both ends in alphabetical order."""
    m = model.container
    chosen = [(i, j) for (i, j, _), x in m["parent"].toDict().items() if x > 0.5]
    if m["middle"].records is not None:
        chosen += [pair for pair, x in m["middle"].toDict().items() if x > 0.5]
    return [tuple(sorted(pair)) for pair in chosen]


def main(name: str = "s_v20_a50_d5") -> None:
    model = build_model(load(name))
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")
    print(f"Cost: {model.objective_value:.0f}")
    print(f"Lower bound: {model.objective_estimation:.1f}")
    print("Edges:", ", ".join(f"{i}-{j}" for i, j in get_edges(model)))


if __name__ == "__main__":
    main(*sys.argv[1:])
