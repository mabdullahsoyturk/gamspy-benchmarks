"""Equitable partitioning: split people into groups that are as similar as possible."""

import sys

import gamspy as gp

from or_library.equitable_partitioning.data_loader import Data, load


def build_model(data: Data, groups: int) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.people, description="people")
    a = gp.Set(m, "a", records=data.attributes, description="attributes")
    g = gp.Set(m, "g", records=range(1, groups + 1), description="groups")

    # Parameters
    value = gp.Parameter(
        m,
        "value",
        domain=[i, a],
        records=data.values,
        description="value of attribute a for person i",
    )
    average = gp.Parameter(
        m,
        "average",
        domain=a,
        description="total value of attribute a in an average group",
    )
    average[a] = gp.Sum(i, value[i, a]) / groups

    # Variables
    join = gp.Variable(
        m,
        "join",
        type="binary",
        domain=[i, g],
        description="1 if person i joins group g",
    )
    above = gp.Variable(
        m,
        "above",
        type="positive",
        domain=[a, g],
        description="how far group g is above the average of attribute a",
    )
    below = gp.Variable(
        m,
        "below",
        type="positive",
        domain=[a, g],
        description="how far group g is below the average of attribute a",
    )

    # Equations
    one_group = gp.Equation(
        m, "one_group", domain=i, description="each person joins exactly one group"
    )
    one_group[i] = gp.Sum(g, join[i, g]) == 1

    # Group sizes differ by at most one person.
    smallest = len(data.people) // groups
    largest = smallest + (len(data.people) % groups > 0)
    min_size = gp.Equation(m, "min_size", domain=g, description="smallest group size")
    min_size[g] = gp.Sum(i, join[i, g]) >= smallest
    max_size = gp.Equation(m, "max_size", domain=g, description="largest group size")
    max_size[g] = gp.Sum(i, join[i, g]) <= largest

    difference = gp.Equation(
        m,
        "difference",
        domain=[a, g],
        description="difference between group g and the average of attribute a",
    )
    difference[a, g] = (
        gp.Sum(i, value[i, a] * join[i, g]) - average[a] == above[a, g] - below[a, g]
    )

    # Objective
    total_difference = gp.Sum([a, g], above[a, g] + below[a, g])

    return gp.Model(
        m,
        "equitable_partitioning",
        equations=[one_group, min_size, max_size, difference],
        problem="MIP",
        sense="min",
        objective=total_difference,
    )


def get_groups(model: gp.Model) -> list[list[int]]:
    """Return the people in each group."""
    join = model.container["join"].records
    chosen = join[join["level"] > 0.5].astype({"i": int, "g": int})
    return [sorted(people) for _, people in chosen.groupby("g")["i"]]


def main(name: str = "epprandom1", groups: str = "8") -> None:
    model = build_model(load(name), int(groups))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total difference from the average {model.objective_value:.2f}")
    for number, people in enumerate(get_groups(model), start=1):
        print(f"Group {number}:", *people)


if __name__ == "__main__":
    main(*sys.argv[1:])
