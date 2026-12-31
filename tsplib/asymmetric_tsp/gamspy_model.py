"""Asymmetric TSP: find the shortest round trip if directions matter.

This formulation starts without any constraint against subtours, which are separate
round trips that each visit only some of the cities. It solves the model, forbids the
subtours in the solution, and repeats until there is a single trip.
"""

import sys
import warnings

import gamspy as gp
from gamspy.exceptions import EmptyEquationWarning

from tsplib.asymmetric_tsp.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.cities, description="cities")
    j = gp.Alias(m, "j", alias_with=i)
    arcs = gp.Set(
        m,
        "arcs",
        domain=[i, j],
        records=data.distances[["from", "to"]],
        description="ordered pairs of different cities",
    )
    s = gp.Set(m, "s", description="subtours found so far")
    inside = gp.Set(m, "inside", domain=[s, i], description="city i is in subtour s")

    # Parameters
    distance = gp.Parameter(
        m,
        "distance",
        domain=[i, j],
        records=data.distances,
        description="distance from city i to city j",
    )

    # Variables
    travel = gp.Variable(
        m,
        "travel",
        type="binary",
        domain=[i, j],
        description="1 if the trip goes directly from city i to city j",
    )

    # Equations
    leave = gp.Equation(m, "leave", domain=i, description="leave every city once")
    leave[i] = gp.Sum(arcs[i, j], travel[i, j]) == 1

    enter = gp.Equation(m, "enter", domain=j, description="enter every city once")
    enter[j] = gp.Sum(arcs[i, j], travel[i, j]) == 1

    break_subtour = gp.Equation(
        m,
        "break_subtour",
        domain=s,
        description="the cities of a subtour can't form a round trip on their own",
    )
    break_subtour[s] = (
        gp.Sum(arcs[i, j].where[inside[s, i] & inside[s, j]], travel[i, j])
        <= gp.Sum(inside[s, i], 1) - 1
    )

    return gp.Model(
        m,
        "atsp",
        equations=[leave, enter, break_subtour],
        problem="MIP",
        sense="min",
        objective=gp.Sum(arcs[i, j], distance[i, j] * travel[i, j]),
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

        travel = model.container["travel"].records
        arcs = travel[travel["level"] > 0.5][["i", "j"]].to_numpy()
        trips = split_into_trips(dict(arcs))
        if len(trips) == 1:
            return trips[0]

        subtours += trips
        s.setRecords(range(len(subtours)))
        inside.setRecords(
            [(number, city) for number, trip in enumerate(subtours) for city in trip]
        )


def split_into_trips(following: dict[str, str]) -> list[list[str]]:
    """Go from each city to the following one, and return the round trips."""
    following = dict(following)
    trips = []
    while following:
        trip = [next(iter(following))]
        while (city := following.pop(trip[-1])) != trip[0]:
            trip.append(city)
        trips.append(trip)
    return trips


def main(name: str = "example") -> None:
    model = build_model(load(name))
    trip = solve(model)
    print(f"{name}: trip length {model.objective_value:g}")
    print(f"Trip: {' '.join(trip)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
