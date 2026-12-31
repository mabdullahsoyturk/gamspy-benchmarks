"""Symmetric TSP: find the shortest round trip that visits every city once.

This is the Miller-Tucker-Zemlin (MTZ) formulation. It is a single model, but
it can be slow even for some instances with about 20 cities. See
subtour_elimination.py for larger instances.
"""

import sys

import gamspy as gp

from tsplib.symmetric_tsp.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    n = len(data.cities)

    # Sets
    i = gp.Set(m, "i", records=data.cities, description="cities")
    j = gp.Alias(m, "j", alias_with=i)
    later = gp.Set(
        m,
        "later",
        domain=i,
        records=data.cities[1:],
        description="cities after the first, where the trip starts",
    )
    arcs = gp.Set(
        m,
        "arcs",
        domain=[i, j],
        records=data.distances[["from", "to"]],
        description="ordered pairs of different cities",
    )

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
    position = gp.Variable(
        m, "position", domain=i, description="position of city i in the trip"
    )
    position.lo[later] = 2
    position.up[later] = n

    # Equations
    leave = gp.Equation(m, "leave", domain=i, description="leave every city once")
    leave[i] = gp.Sum(arcs[i, j], travel[i, j]) == 1

    enter = gp.Equation(m, "enter", domain=j, description="enter every city once")
    enter[j] = gp.Sum(arcs[i, j], travel[i, j]) == 1

    follow = gp.Equation(
        m,
        "follow",
        domain=[i, j],
        description="if the trip goes from i to j, then j has a later position",
    )
    follow[arcs[i, j]].where[later[i] & later[j]] = position[j] >= position[i] + 1 - (
        n - 1
    ) * (1 - travel[i, j])

    return gp.Model(
        m,
        "tsp_mtz",
        equations=[leave, enter, follow],
        problem="MIP",
        sense="min",
        objective=gp.Sum(arcs[i, j], distance[i, j] * travel[i, j]),
    )


def get_trip(model: gp.Model) -> list[str]:
    """Return the cities in the order of the solution, starting with city 1."""
    travel = model.container["travel"].records
    following = dict(travel[travel["level"] > 0.5][["i", "j"]].to_numpy())
    trip = ["1"]
    while following[trip[-1]] != "1":
        trip.append(following[trip[-1]])
    return trip


def main(name: str = "example") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: trip length {model.objective_value:g}")
    print(f"Trip: {' '.join(get_trip(model))}")


if __name__ == "__main__":
    main(*sys.argv[1:])
