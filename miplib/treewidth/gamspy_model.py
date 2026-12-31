"""Find the treewidth of a graph with an order in which the vertices are removed."""

import sys

import gamspy as gp

from miplib.treewidth.data_loader import Edges, load


def build_model(edges: Edges) -> gp.Model:
    m = gp.Container()
    vertices = sorted({vertex for edge in edges for vertex in edge})

    # Sets
    i = gp.Set(m, "i", records=vertices, description="vertices")
    j = gp.Alias(m, "j", alias_with=i)
    k = gp.Alias(m, "k", alias_with=i)
    edge = gp.Set(m, "edge", domain=[i, j], records=edges, description="edges")

    # Variables
    before = gp.Variable(
        m,
        "before",
        type="binary",
        domain=[i, j],
        description="1 if vertex i is removed before vertex j",
    )
    arc = gp.Variable(
        m,
        "arc",
        type="binary",
        domain=[i, j],
        description="1 if i and j have an edge when i is removed",
    )
    width = gp.Variable(m, "width", type="positive", description="largest degree")

    # Equations
    first = gp.Equation(m, "first", domain=[i, j], description="one vertex is first")
    first[i, j].where[i.val < j.val] = before[i, j] + before[j, i] == 1
    order = gp.Equation(
        m, "order", domain=[i, j, k], description="three vertices are not in a circle"
    )
    order[i, j, k].where[(i.val < j.val) & (i.val < k.val) & (j.val != k.val)] = (
        before[i, j] + before[j, k] + before[k, i] <= 2
    )
    later = gp.Equation(m, "later", domain=[i, j], description="j is still there")
    later[i, j].where[i.val != j.val] = arc[i, j] <= before[i, j]
    given = gp.Equation(m, "given", domain=[i, j], description="edges of the graph")
    given[edge[i, j]] = arc[i, j] + arc[j, i] == 1
    # If i is removed, all its neighbors get an edge between each other.
    fill = gp.Equation(
        m, "fill", domain=[i, j, k], description="two neighbors of i have an edge"
    )
    fill[i, j, k].where[(j.val < k.val) & (i.val != j.val) & (i.val != k.val)] = (
        arc[j, k] + arc[k, j] >= arc[i, j] + arc[i, k] - 1
    )
    degree = gp.Equation(
        m, "degree", domain=i, description="neighbors when i is removed"
    )
    degree[i] = gp.Sum(j.where[i.val != j.val], arc[i, j]) <= width

    return gp.Model(
        m,
        "treewidth",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=1 * width,
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The width is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def get_order(model: gp.Model) -> list[int]:
    """Return the vertices in the order in which they are removed."""
    records = model.container["before"].records
    later = records.groupby("i", observed=True)["level"].sum().round()
    return [int(vertex) for vertex in later.sort_values(ascending=False).index]


def main(name: str = "myciel3") -> None:
    model = build_model(load(name))
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")
    print(f"Width: {model.objective_value:.0f}")
    print(f"Lower bound: {model.objective_estimation:.1f}")
    print("Order:", ", ".join(map(str, get_order(model))))


if __name__ == "__main__":
    main(*sys.argv[1:])
