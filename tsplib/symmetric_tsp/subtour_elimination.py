"""Symmetric TSP: find the shortest round trip that visits every city once.

This formulation starts without any constraint against subtours, which are separate
round trips that each visit only some of the cities. It solves the model, forbids the
subtours in the solution, and repeats until there is a single trip.
"""

import sys
import warnings

import gamspy as gp
from gamspy.exceptions import EmptyEquationWarning

from tsplib.symmetric_tsp.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # The distance is the same in both directions, so each pair is used only once.
    pairs = data.distances.query("`from` < to")

    # Sets
    i = gp.Set(m, "i", records=data.cities, description="cities")
    j = gp.Alias(m, "j", alias_with=i)
    edges = gp.Set(
        m,
        "edges",
        domain=[i, j],
        records=pairs[["from", "to"]],
        description="pairs of cities",
    )
    s = gp.Set(m, "s", description="subtours found so far")
    inside = gp.Set(m, "inside", domain=[s, i], description="city i is in subtour s")

    # Parameters
    distance = gp.Parameter(
        m,
        "distance",
        domain=[i, j],
        records=pairs,
        description="distance between cities i and j",
    )

    # Variables
    use = gp.Variable(
        m,
        "use",
        type="binary",
        domain=[i, j],
        description="1 if the trip goes directly between cities i and j",
    )

    # Equations
    visit = gp.Equation(
        m, "visit", domain=i, description="the trip uses two edges at every city"
    )
    visit[i] = gp.Sum(edges[i, j], use[i, j]) + gp.Sum(edges[j, i], use[j, i]) == 2

    break_subtour = gp.Equation(
        m,
        "break_subtour",
        domain=s,
        description="the cities of a subtour can't form a round trip on their own",
    )
    break_subtour[s] = (
        gp.Sum(edges[i, j].where[inside[s, i] & inside[s, j]], use[i, j])
        <= gp.Sum(inside[s, i], 1) - 1
    )

    return gp.Model(
        m,
        "tsp_subtour",
        equations=[visit, break_subtour],
        problem="MIP",
        sense="min",
        objective=gp.Sum(edges[i, j], distance[i, j] * use[i, j]),
    )


def solve(model: gp.Model) -> list[str]:
    """Solve the model until its solution is a single trip, and return that trip."""
    s, inside = model.container["s"], model.container["inside"]
    subtours = []
    while True:
        with warnings.catch_warnings():
            # In the first round there are no subtours, so break_subtour is empty.
            warnings.simplefilter("ignore", EmptyEquationWarning)
            # A zero gap makes the solver prove the exact optimum.
            model.solve(options=gp.Options(relative_optimality_gap=0))
        if model.status != gp.ModelStatus.OptimalGlobal:
            raise RuntimeError(f"Not solved to optimality: {model.status.name}")

        use = model.container["use"].records
        trips = split_into_trips(use[use["level"] > 0.5][["i", "j"]].to_numpy())
        if len(trips) == 1:
            return trips[0]

        subtours += trips
        s.setRecords(range(len(subtours)))
        inside.setRecords(
            [(number, city) for number, trip in enumerate(subtours) for city in trip]
        )


def split_into_trips(edges) -> list[list[str]]:
    """Follow the edges from city to city, and return each round trip they form."""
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
    model = build_model(load(name))
    trip = solve(model)
    print(f"{name}: trip length {model.objective_value:g}")
    print(f"Trip: {' '.join(trip)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
