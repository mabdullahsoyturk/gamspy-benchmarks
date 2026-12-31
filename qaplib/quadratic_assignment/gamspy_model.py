"""Quadratic assignment: place facilities so that goods travel as little as possible."""

import sys

import gamspy as gp

from qaplib.quadratic_assignment.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.facilities, description="facilities")
    j = gp.Alias(m, "j", alias_with=i)
    k = gp.Set(m, "k", records=data.locations, description="locations")
    l = gp.Alias(m, "l", alias_with=k)  # noqa: E741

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

    # Variables
    assign = gp.Variable(
        m,
        "assign",
        type="binary",
        domain=[i, k],
        description="1 if facility i is placed at location k",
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

    return gp.Model(
        m,
        "quadratic_assignment",
        equations=[place_facility, fill_location],
        problem="MIQCP",
        sense="min",
        objective=gp.Sum(
            [i, j, k, l], flow[i, j] * distance[k, l] * assign[i, k] * assign[j, l]
        ),
    )


def get_assignment(model: gp.Model) -> dict[int, int]:
    """Return the location of each facility."""
    assign = model.container["assign"].records
    chosen = assign[assign["level"] > 0.5]
    return dict(zip(chosen["i"].astype(int), chosen["k"].astype(int), strict=True))


def main(name: str = "chr12a") -> None:
    model = build_model(load(name))
    # The objective isn't convex. GAMSPy's default solver for this type of model, SBB,
    # can then stop at a solution that isn't the best one. CPLEX finds the best one.
    # A zero gap makes the solver prove the exact optimum.
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total cost {model.objective_value:g}")
    for facility, location in get_assignment(model).items():
        print(f"Facility {facility} is placed at location {location}")


if __name__ == "__main__":
    main(*sys.argv[1:])
