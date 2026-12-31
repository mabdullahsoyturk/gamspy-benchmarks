"""Quadratic assignment: place facilities so that goods travel as little as possible.

This formulation is linear. It replaces each product of two assignments with a variable
of its own, but only for pairs of facilities that have a flow between them.
"""

import sys

import gamspy as gp

from qaplib.quadratic_assignment.data_loader import Data, load
from qaplib.quadratic_assignment.gamspy_model import get_assignment


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.facilities, description="facilities")
    j = gp.Alias(m, "j", alias_with=i)
    k = gp.Set(m, "k", records=data.locations, description="locations")
    l = gp.Alias(m, "l", alias_with=k)  # noqa: E741
    pairs = gp.Set(
        m,
        "pairs",
        domain=[i, j],
        description="pairs of facilities with a flow in at least one direction",
    )

    # Parameters
    flow = gp.Parameter(
        m,
        "flow",
        domain=[i, j],
        records=data.flows,
        description="flow from facility i to facility j",
    )
    distance = gp.Parameter(
        m,
        "distance",
        domain=[k, l],
        records=data.distances,
        description="distance from location k to location l",
    )
    # Each pair is used only once, so its cost covers both directions.
    pairs[i, j] = (gp.Ord(i) < gp.Ord(j)) & (flow[i, j] + flow[j, i] > 0)
    different = gp.Ord(k) != gp.Ord(l)

    # Variables
    assign = gp.Variable(
        m,
        "assign",
        type="binary",
        domain=[i, k],
        description="1 if facility i is placed at location k",
    )
    both = gp.Variable(
        m,
        "both",
        type="positive",
        domain=[i, k, j, l],
        description="1 if facility i is placed at k and facility j at l",
    )

    # Equations
    place_facility = gp.Equation(
        m, "place_facility", domain=i, description="every facility gets one location"
    )
    place_facility[i] = gp.Sum(k, assign[i, k]) == 1

    fill_location = gp.Equation(
        m, "fill_location", domain=k, description="every location gets one facility"
    )
    fill_location[k] = gp.Sum(i, assign[i, k]) == 1

    link_first = gp.Equation(
        m,
        "link_first",
        domain=[i, j, k],
        description="if i is placed at k, then j is placed at one other location",
    )
    link_first[pairs[i, j], k] = (
        gp.Sum(l.where[different], both[i, k, j, l]) == assign[i, k]
    )

    link_second = gp.Equation(
        m,
        "link_second",
        domain=[i, j, l],
        description="if j is placed at l, then i is placed at one other location",
    )
    link_second[pairs[i, j], l] = (
        gp.Sum(k.where[different], both[i, k, j, l]) == assign[j, l]
    )

    cost = flow[i, j] * distance[k, l] + flow[j, i] * distance[l, k]
    return gp.Model(
        m,
        "qap_linearized",
        equations=[place_facility, fill_location, link_first, link_second],
        problem="MIP",
        sense="min",
        objective=gp.Sum(
            [pairs[i, j], k, l], (cost * both[i, k, j, l]).where[different]
        ),
    )


def main(name: str = "chr12a") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total cost {model.objective_value:g}")
    for facility, location in get_assignment(model).items():
        print(f"Facility {facility} is placed at location {location}")


if __name__ == "__main__":
    main(*sys.argv[1:])
