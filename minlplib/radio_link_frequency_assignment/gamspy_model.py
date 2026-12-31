"""Radio link frequency assignment: give each radio link a frequency."""

import sys

import gamspy as gp
import numpy as np

from minlplib.radio_link_frequency_assignment.data_loader import (
    Data,
    compute_costs,
    load,
)

# Combinations of choices with this cost are left out. A solution that costs less is
# still optimal, because it is better than every solution with such a combination.
TOO_MUCH = 1000


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    most = max(len(both) for both in data.choices.values())

    # Sets
    i = gp.Set(m, "i", records=list(data.choices), description="pairs of links")
    j = gp.Alias(m, "j", i)
    f = gp.Set(
        m,
        "f",
        records=[f"choice-{number}" for number in range(most)],
        description="choices",
    )
    g = gp.Alias(m, "g", f)
    possible = gp.Set(
        m,
        "possible",
        domain=[i, f],
        records=[
            (pair, f"choice-{number}")
            for pair, both in data.choices.items()
            for number in both.index
        ],
        description="choices of a pair of links",
    )

    # Parameters
    cost = gp.Parameter(
        m,
        "cost",
        domain=[i, j, f, g],
        records=[
            (*pairs, f"choice-{one}", f"choice-{two}", value)
            for pairs, table in compute_costs(data).items()
            for (one, two), value in np.ndenumerate(table)
            if value
        ],
        description="of the violated limits",
    )
    near = gp.Set(m, "near", domain=[i, j], description="pairs with common limits")
    near[i, j] = gp.Sum([f, g], cost[i, j, f, g]) > 0
    combination = gp.Set(
        m, "combination", domain=[i, j, f, g], description="allowed combinations"
    )
    combination[near[i, j], f, g] = (
        possible[i, f] & possible[j, g] & (cost[i, j, f, g] < TOO_MUCH)
    )

    # Variables
    choose = gp.Variable(
        m, "choose", type="binary", domain=[i, f], description="1 for this choice"
    )
    both = gp.Variable(
        m,
        "both",
        type="positive",
        domain=[i, j, f, g],
        description="1 for these two choices",
    )

    # Equations
    one_choice = gp.Equation(m, "one_choice", domain=i, description="for each pair")
    one_choice[i] = gp.Sum(possible[i, f], choose[i, f]) == 1
    first_fits = gp.Equation(
        m, "first_fits", domain=[i, j, f], description="combination has the choice of i"
    )
    first_fits[near[i, j], f].where[possible[i, f]] = (
        gp.Sum(combination[i, j, f, g], both[i, j, f, g]) == choose[i, f]
    )
    second_fits = gp.Equation(
        m,
        "second_fits",
        domain=[i, j, g],
        description="combination has the choice of j",
    )
    second_fits[near[i, j], g].where[possible[j, g]] = (
        gp.Sum(combination[i, j, f, g], both[i, j, f, g]) == choose[j, g]
    )

    # Objective
    return gp.Model(
        m,
        "radio_link_frequency_assignment",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(combination, cost[combination] * both[combination]),
    )


def solve(model: gp.Model) -> None:
    # All costs are integers, so a gap below 1 proves that the solution is optimal. The
    # interior point method is much faster for the first relaxation.
    model.solve(
        solver="CPLEX",
        options=gp.Options(
            absolute_optimality_gap=0.99, relative_optimality_gap=0, threads=4
        ),
        # Start with the barrier method, go on with the primal simplex, and look ahead a
        # bit before branching. This is several times faster here.
        solver_options={"startalg": 4, "subalg": 1, "varsel": 4},
    )
    if model.objective_value >= TOO_MUCH:
        raise RuntimeError("The model leaves out combinations that may be needed")


def main() -> None:
    data = load(*sys.argv[1:2])
    model = build_model(data)
    solve(model)

    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Cost: {model.objective_value:.0f}, bound {model.objective_estimation:.1f}")
    for (pair, choice), chosen in model.container["choose"].toDict().items():
        if chosen > 0.5:
            both = data.choices[pair].iloc[int(choice.removeprefix("choice-"))]
            print(", ".join(f"link {link}: {value}" for link, value in both.items()))


if __name__ == "__main__":
    main()
