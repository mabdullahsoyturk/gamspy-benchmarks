"""Find the shortest string in which the two copies of each letter have their gap."""

import sys
from string import ascii_uppercase

import gamspy as gp


def build_model(letters: int, length: int) -> gp.Model:
    """Build the model for a string with the first letters and this length."""
    m = gp.Container()

    # Sets
    k = gp.Set(
        m, "k", records=range(1, letters + 1), description="letters by their number"
    )
    p = gp.Set(m, "p", records=range(1, length + 1), description="positions")
    q = gp.Alias(m, "q", alias_with=p)
    fits = gp.Set(
        m, "fits", domain=[k, p], description="there is a position for the second copy"
    )
    fits[k, p] = p.val + k.val + 1 <= length

    # Variables
    first = gp.Variable(
        m,
        "first",
        type="binary",
        domain=[k, p],
        description="1 if the first copy of the letter is here",
    )

    # Equations
    once = gp.Equation(m, "once", domain=k, description="place each letter")
    once[k] = gp.Sum(fits[k, p], first[k, p]) == 1
    no_overlap = gp.Equation(
        m, "no_overlap", domain=p, description="a position has at most one letter"
    )
    no_overlap[p] = (
        gp.Sum(fits[k, p], first[k, p])
        + gp.Sum(fits[k, q].where[q.val + k.val + 1 == p.val], first[k, q])
        <= 1
    )

    return gp.Model(
        m,
        "letters_at_fixed_distance",
        equations=[once, no_overlap],
        problem=gp.Problem.MIP,
        sense=gp.Sense.FEASIBILITY,
    )


def get_string(model: gp.Model) -> str:
    """Return the string, with a hyphen for each position without a letter."""
    string = ["-"] * len(model.container["p"])
    for (letter, position), value in model.container["first"].toDict().items():
        if value > 0.5:
            number, start = int(letter), int(position) - 1
            string[start] = string[start + number + 1] = ascii_uppercase[number - 1]
    return "".join(string)


def solve(letters: int) -> str:
    """Return a shortest string. Start without hyphens, and add one at a time."""
    length = 2 * letters
    while True:
        model = build_model(letters, length)
        model.solve(solver="CPLEX")
        if model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
            return get_string(model)
        if model.status != gp.ModelStatus.IntegerInfeasible:
            sys.exit(f"The model with length {length} stopped: {model.status.name}")
        print(f"There is no string with length {length}")
        length += 1


def main(letters: int) -> None:
    string = solve(letters)
    print(f"Length {len(string)}: {string}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 26)
