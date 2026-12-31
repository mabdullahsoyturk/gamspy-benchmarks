"""Hamiltonian cycle: find a round trip along the edges that visits every node once.

This formulation starts without any constraint against subtours, which are separate
round trips that each visit only some of the nodes. It solves the model, forbids the
subtours in the solution, and repeats until there is a single trip.
"""

import sys
import warnings

import gamspy as gp
from gamspy.exceptions import EmptyEquationWarning

from tsplib.hamiltonian_cycle.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.nodes, description="nodes")
    j = gp.Alias(m, "j", alias_with=i)
    edges = gp.Set(
        m, "edges", domain=[i, j], records=data.edges, description="edges of the graph"
    )
    s = gp.Set(m, "s", description="subtours found so far")
    inside = gp.Set(m, "inside", domain=[s, i], description="node i is in subtour s")

    # Variables
    use = gp.Variable(
        m,
        "use",
        type="binary",
        domain=[i, j],
        description="1 if the trip uses the edge between nodes i and j",
    )

    # Equations
    visit = gp.Equation(
        m, "visit", domain=i, description="the trip uses two edges at every node"
    )
    visit[i] = gp.Sum(edges[i, j], use[i, j]) + gp.Sum(edges[j, i], use[j, i]) == 2

    break_subtour = gp.Equation(
        m,
        "break_subtour",
        domain=s,
        description="the nodes of a subtour can't form a round trip on their own",
    )
    break_subtour[s] = (
        gp.Sum(edges[i, j].where[inside[s, i] & inside[s, j]], use[i, j])
        <= gp.Sum(inside[s, i], 1) - 1
    )

    # Any round trip will do, so there is no objective.
    return gp.Model(
        m,
        "hamiltonian_cycle",
        equations=[visit, break_subtour],
        problem="MIP",
        sense="FEASIBILITY",
    )


def solve(model: gp.Model) -> list[str] | None:
    """Return a trip through all nodes, or None if there isn't one."""
    s, inside = model.container["s"], model.container["inside"]
    subtours = []
    while True:
        with warnings.catch_warnings():
            # In the first round there are no subtours, so break_subtour is empty.
            warnings.simplefilter("ignore", EmptyEquationWarning)
            model.solve()
        if model.status in (
            gp.ModelStatus.IntegerInfeasible,
            gp.ModelStatus.InfeasibleGlobal,
        ):
            return None
        if model.status != gp.ModelStatus.OptimalGlobal:
            raise RuntimeError(f"No answer was found: {model.status.name}")

        use = model.container["use"].records
        trips = split_into_trips(use[use["level"] > 0.5][["i", "j"]].to_numpy())
        if len(trips) == 1:
            return trips[0]

        subtours += trips
        s.setRecords(range(len(subtours)))
        inside.setRecords(
            [(number, node) for number, trip in enumerate(subtours) for node in trip]
        )


def split_into_trips(edges) -> list[list[str]]:
    """Follow the edges from node to node, and return each round trip they form."""
    neighbors = {}
    for a, b in edges:
        neighbors.setdefault(a, []).append(b)
        neighbors.setdefault(b, []).append(a)

    trips = []
    while neighbors:
        trip = [next(iter(neighbors))]
        while following := [c for c in neighbors.pop(trip[-1]) if c in neighbors]:
            trip.append(following[0])
        trips.append(trip)
    return trips


def main(name: str = "example") -> None:
    trip = solve(build_model(load(name)))
    if trip is None:
        sys.exit(f"{name} has no Hamiltonian cycle.")
    print(f"{name}: found a round trip through all {len(trip)} nodes")
    print(f"Trip: {' '.join(trip)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
