"""Find the genus of a graph: how many handles a surface needs to draw it."""

import sys
from collections import defaultdict

import gamspy as gp

from miplib.graph_genus.data_loader import Edges, load


def get_shortest_cycle(neighbors: dict[str, list[str]]) -> int:
    """Return the number of edges in the shortest cycle of the graph."""
    shortest = len(neighbors)
    for start in neighbors:
        distance, parent, todo = {start: 0}, {start: ""}, [start]
        for vertex in todo:
            for other in neighbors[vertex]:
                if other not in distance:
                    distance[other] = distance[vertex] + 1
                    parent[other] = vertex
                    todo.append(other)
                elif other != parent[vertex]:
                    cycle = distance[vertex] + distance[other] + 1
                    shortest = min(shortest, cycle)
    return shortest


def build_model(edges: Edges) -> gp.Model:
    m = gp.Container()
    arcs = [*edges, *((two, one) for one, two in edges)]
    neighbors = defaultdict(list)
    for one, two in arcs:
        neighbors[one].append(two)
    shortest = get_shortest_cycle(neighbors)
    # Each edge is a side of a face two times. By Euler's formula, there are never more
    # faces than on a sphere.
    sphere = len(edges) - len(neighbors) + 2
    most_faces = min(2 * len(edges) // shortest, sphere)

    # Sets
    v = gp.Set(m, "v", records=list(neighbors), description="vertices")
    u = gp.Alias(m, "u", alias_with=v)
    w = gp.Alias(m, "w", alias_with=v)
    f = gp.Set(m, "f", records=range(1, most_faces + 1), description="faces")
    arc = gp.Set(
        m, "arc", domain=[u, v], records=arcs, description="both directions of an edge"
    )
    turn = gp.Set(
        m,
        "turn",
        domain=[u, v, w],
        description="a face can go from u over v to w",
    )
    turn[u, v, w] = arc[u, v] & arc[v, w] & ~gp.math.same_as(u, w)
    last = gp.Set(
        m,
        "last",
        domain=[v, u],
        records=[(vertex, near[-1]) for vertex, near in neighbors.items()],
        description="last neighbor in the order around v",
    )

    # Parameters
    degree = gp.Parameter(m, "degree", domain=v, description="number of neighbors")
    degree[v] = gp.Sum(arc[u, v], 1)

    # Variables
    used = gp.Variable(
        m, "used", type="binary", domain=f, description="1 if the face exists"
    )
    side = gp.Variable(
        m,
        "side",
        type="binary",
        domain=[u, v, f],
        description="1 if the arc is a side of the face",
    )
    follows = gp.Variable(
        m,
        "follows",
        type="binary",
        domain=[u, v, w],
        description="1 if w comes after u in the order around v",
    )
    place = gp.Variable(
        m,
        "place",
        type="positive",
        domain=[v, u],
        description="place of u in the order around v",
    )
    genus = gp.Variable(m, "genus", type="integer", description="number of handles")
    place.up[v, u] = degree[v] - 1

    # Equations
    one_face = gp.Equation(m, "one_face", domain=[u, v], description="face of an arc")
    one_face[arc[u, v]] = gp.Sum(f, side[u, v, f]) == 1
    long = gp.Equation(m, "long", domain=f, description="sides that a face needs")
    long[f] = gp.Sum(arc[u, v], side[u, v, f]) >= shortest * used[f]
    closed = gp.Equation(m, "closed", domain=[v, f], description="a face is closed")
    closed[v, f] = gp.Sum(arc[u, v], side[u, v, f]) == gp.Sum(arc[v, w], side[v, w, f])
    after = gp.Equation(m, "after", domain=[u, v], description="one neighbor after u")
    after[arc[u, v]] = gp.Sum(turn[u, v, w], follows[u, v, w]) == 1
    ahead = gp.Equation(m, "ahead", domain=[v, w], description="one before w")
    ahead[arc[v, w]] = gp.Sum(turn[u, v, w], follows[u, v, w]) == 1
    # If w comes after u around v, the face of the arc (u, v) goes on with (v, w).
    forward = gp.Equation(
        m, "forward", domain=[u, v, w, f], description="next arc of a face"
    )
    forward[turn[u, v, w], f] = side[v, w, f] >= side[u, v, f] + follows[u, v, w] - 1
    backward = gp.Equation(
        m, "backward", domain=[u, v, w, f], description="arc before in a face"
    )
    backward[turn[u, v, w], f] = side[u, v, f] >= side[v, w, f] + follows[u, v, w] - 1
    circle = gp.Equation(
        m, "circle", domain=[u, v, w], description="all neighbors are in one circle"
    )
    circle[turn[u, v, w]].where[~last[v, u]] = place[v, w] >= place[v, u] + 1 - degree[
        v
    ] * (1 - follows[u, v, w])
    euler = gp.Equation(m, "euler", description="formula of Euler")
    euler[...] = len(neighbors) - len(edges) + gp.Sum(f, used[f]) == 2 - 2 * genus
    sort = gp.Equation(m, "sort", domain=f, description="use the first faces")
    sort[f].where[f.val > 1] = used[f] <= used[f.lag(1)]

    return gp.Model(
        m,
        "graph_genus",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=1 * genus,
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The genus is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def main(name: str = "k5") -> None:
    edges = load(name)
    if not edges:
        print("The graph can be drawn on a sphere")
        return
    model = build_model(edges)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")
    print(f"Genus: {model.objective_value:.0f}")
    print(f"Lower bound: {model.objective_estimation:.1f}")
    print(f"Faces: {model.container['used'].toDense().sum():.0f}")


if __name__ == "__main__":
    main(*sys.argv[1:])
