"""Color the numbers with two colors so that no Pythagorean triple has one color."""

import sys

import gamspy as gp

from miplib.pythagorean_triples.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    names = {triple: "-".join(map(str, triple)) for triple in data.triples}
    numbers = sorted({number for triple in data.triples for number in triple})

    # Sets
    t = gp.Set(m, "t", records=names.values(), description="triples")
    i = gp.Set(m, "i", records=numbers, description="numbers")
    has = gp.Set(
        m,
        "has",
        domain=[t, i],
        records=[(name, number) for triple, name in names.items() for number in triple],
        description="the number is in the triple",
    )

    # Variables
    red = gp.Variable(
        m, "red", type="binary", domain=i, description="1 if red, 0 if blue"
    )

    # Equations
    not_blue = gp.Equation(m, "not_blue", domain=t, description="one number is red")
    not_blue[t] = gp.Sum(has[t, i], red[i]) >= 1
    not_red = gp.Equation(m, "not_red", domain=t, description="one number is blue")
    not_red[t] = gp.Sum(has[t, i], red[i]) <= 2

    return gp.Model(
        m,
        "pythagorean_triples",
        equations=[not_blue, not_red],
        problem=gp.Problem.MIP,
        sense=gp.Sense.FEASIBILITY,
    )


def get_red(model: gp.Model, data: Data) -> set[int]:
    """Return all red numbers, also those of the triples that aren't in the model."""
    color = {
        int(number): value > 0.5
        for number, value in model.container["red"].toDict().items()
    }
    # Go back from the last triple that was removed to the first one.
    for triple, free in reversed(data.removed):
        one, two = (color.setdefault(n, False) for n in triple if n != free)
        color[free] = not one if one == two else False
    return {number for number, red in color.items() if red}


def main(limit: int) -> None:
    data = load(limit)
    model = build_model(data)
    model.solve(solver="CPLEX")
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No coloring found: {model.status.name}")

    red = get_red(model, data)
    print(f"{len(data.triples) + len(data.removed)} triples have two colors.")
    print(f"Red numbers: {', '.join(map(str, sorted(red)))}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1000)
