"""Choose the parts of a protein with the lowest energy."""

import sys

import gamspy as gp

from miplib.protein_design.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(
        m,
        "i",
        records=sorted(data.energy.index.unique("i")),
        description="positions in the protein",
    )
    j = gp.Alias(m, "j", i)
    a = gp.Set(
        m, "a", records=sorted(data.energy.index.unique("a")), description="choices"
    )
    b = gp.Alias(m, "b", a)
    possible = gp.Set(
        m,
        "possible",
        domain=[i, a],
        records=data.energy.index.tolist(),
        description="choices for the position",
    )
    fit = gp.Set(
        m,
        "fit",
        domain=[i, a, j, b],
        records=data.pair_energy.index.tolist(),
        description="choices for two positions that are possible together",
    )
    pair = gp.Set(
        m,
        "pair",
        domain=[i, j],
        records=data.pair_energy.index.droplevel(["a", "b"]).unique().tolist(),
        description="two positions",
    )

    # Parameters
    energy = gp.Parameter(
        m,
        "energy",
        domain=[i, a],
        records=data.energy.reset_index(),
        description="energy of the choice",
    )
    pair_energy = gp.Parameter(
        m,
        "pair_energy",
        domain=[i, a, j, b],
        records=data.pair_energy.reset_index(),
        description="energy between two positions",
    )

    # Variables
    choose = gp.Variable(
        m,
        "choose",
        type="binary",
        domain=[i, a],
        description="1 if the position has this choice",
    )
    both = gp.Variable(
        m,
        "both",
        type="positive",
        domain=[i, a, j, b],
        description="1 if both positions have these choices",
    )

    # Equations
    one_choice = gp.Equation(m, "one_choice", domain=i, description="one choice")
    one_choice[i] = gp.Sum(possible[i, a], choose[i, a]) == 1
    left = gp.Equation(
        m, "left", domain=[i, a, j], description="agree with the first position"
    )
    left[possible[i, a], j].where[pair[i, j]] = (
        gp.Sum(fit[i, a, j, b], both[i, a, j, b]) == choose[i, a]
    )
    right = gp.Equation(
        m, "right", domain=[i, j, b], description="agree with the second position"
    )
    right[i, possible[j, b]].where[pair[i, j]] = (
        gp.Sum(fit[i, a, j, b], both[i, a, j, b]) == choose[j, b]
    )

    return gp.Model(
        m,
        "protein_design",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(possible[i, a], energy[i, a] * choose[i, a])
        + gp.Sum(fit[i, a, j, b], pair_energy[i, a, j, b] * both[i, a, j, b]),
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The best value is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def main(name: str = "1PGB.11p.9aa.usingEref_self") -> None:
    model = build_model(load(name))
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Energy: {model.objective_value:.0f}")
    print(f"Lower bound: {model.objective_estimation:.1f}")
    choose = model.container["choose"].records
    for position, choice in choose[choose["level"] > 0.5].iloc[:, :2].to_numpy():
        print(f"  position {position}: choice {choice}")


if __name__ == "__main__":
    main(*sys.argv[1:])
