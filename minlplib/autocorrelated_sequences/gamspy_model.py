"""Low autocorrelated binary sequences: find a sequence that isn't similar to itself."""

import sys

import gamspy as gp

from minlplib.autocorrelated_sequences.data_loader import Data, load

# All values are whole numbers, so a gap below 1 is enough.
OPTIONS = gp.Options(relative_optimality_gap=0, absolute_optimality_gap=0.99)


def find_constant(data: Data) -> int:
    """Return the value of a sequence with only one sign, which MINLPLib subtracts."""
    windows = data.length - data.window + 1
    return windows * sum(terms**2 for terms in range(1, data.window))


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    windows = data.length - data.window + 1

    # Sets
    i = gp.Set(m, "i", records=range(1, data.length + 1), description="places")
    w = gp.Set(m, "w", records=range(1, windows + 1), description="windows")
    d = gp.Set(m, "d", records=range(1, data.window), description="distances")
    c = gp.Set(
        m,
        "c",
        records=range(2 - data.window, data.window - 1),
        description="whole numbers between two values of a sum",
    )

    # Variables
    plus = gp.Variable(m, "plus", type="binary", domain=i, description="1 for a +1")
    differ = gp.Variable(
        m,
        "differ",
        type="positive",
        domain=[i, d],
        description="1 if this place and the one at the distance have other signs",
    )
    total = gp.Variable(
        m, "total", domain=[w, d], description="autocorrelation of the window"
    )
    square = gp.Variable(
        m, "square", type="positive", domain=[w, d], description="its square"
    )
    # Changing all signs doesn't change the value.
    plus.fx["1"] = 1

    # Equations
    place, distance = gp.Ord(i), gp.Ord(d)
    other = plus[i.lead(distance)]
    inside = place + distance <= data.length
    more = gp.Equation(m, "more", domain=[i, d], description="+1 and then -1")
    more[i, d].where[inside] = differ[i, d] >= plus[i] - other
    less = gp.Equation(m, "less", domain=[i, d], description="-1 and then +1")
    less[i, d].where[inside] = differ[i, d] >= other - plus[i]
    both_minus = gp.Equation(m, "both_minus", domain=[i, d], description="same sign")
    both_minus[i, d].where[inside] = differ[i, d] <= plus[i] + other
    both_plus = gp.Equation(m, "both_plus", domain=[i, d], description="same sign")
    both_plus[i, d].where[inside] = differ[i, d] <= 2 - plus[i] - other

    in_window = (place >= gp.Ord(w)) & (place + distance <= gp.Ord(w) + data.window - 1)
    add_up = gp.Equation(
        m, "add_up", domain=[w, d], description="products of signs at this distance"
    )
    add_up[w, d] = total[w, d] == gp.Sum(i.where[in_window], 1 - 2 * differ[i, d])
    # The sum has this many terms, so it is odd or even like their number.
    terms = data.window - distance
    between = (gp.math.abs(c.val) < terms) & (
        gp.math.mod(gp.math.abs(c.val) + terms, 2) == 1
    )
    above = gp.Equation(
        m,
        "above",
        domain=[w, d, c],
        description="line through the squares of c - 1 and c + 1",
    )
    above[w, d, c].where[between] = square[w, d] >= 2 * c.val * total[w, d] - (
        gp.math.sqr(c.val) - 1
    )

    # Objective
    return gp.Model(
        m,
        "autocorrelated_sequences",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum([w, d], square[w, d]),
    )


def main() -> None:
    data = load(*sys.argv[1:2])
    model = build_model(data)
    model.solve(options=OPTIONS)

    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    value = round(model.objective_value)
    print(f"Sum of the squares: {value:,}")
    print(f"Without the constant, as on MINLPLib: {value - find_constant(data):,}")
    signs = model.container["plus"].toDict().values()
    print("Sequence:", "".join("+" if sign > 0.5 else "-" for sign in signs))


if __name__ == "__main__":
    main()
