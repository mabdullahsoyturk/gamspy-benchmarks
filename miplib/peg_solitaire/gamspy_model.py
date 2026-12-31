"""Find jumps that leave only one peg on the board."""

import sys

import gamspy as gp

from miplib.peg_solitaire.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    # Each jump removes one peg.
    moves = sum(data.pegs.values()) - 1

    # Sets
    h = gp.Set(m, "h", records=list(data.pegs), description="holes")
    j = gp.Set(m, "j", records=data.jumps.index, description="possible jumps")
    t = gp.Set(m, "t", records=range(1, moves + 1), description="moves")
    start, over, end = (
        gp.Set(
            m,
            name,
            domain=[j, h],
            records=data.jumps[name].reset_index(),
            description=text,
        )
        for name, text in (
            ("start", "the peg comes from this hole"),
            ("over", "the peg in this hole is removed"),
            ("end", "the peg goes to this hole"),
        )
    )

    # Parameters
    at_start = gp.Parameter(
        m,
        "at_start",
        domain=h,
        records=list(data.pegs.items()),
        description="1 if there is a peg at the start",
    )

    # Variables
    jump = gp.Variable(
        m,
        "jump",
        type="binary",
        domain=[j, t],
        description="1 if this is the jump of the move",
    )
    peg = gp.Variable(
        m,
        "peg",
        type="binary",
        domain=[h, t],
        description="1 if there is a peg after the move",
    )

    if data.last:
        peg.fx[data.last, str(moves)] = 1

    # Equations
    # A lag before the first move is zero.
    before = at_start[h].where[gp.Ord(t) == 1] + peg[h, t.lag(1)]
    removed = gp.Sum(start[j, h], jump[j, t]) + gp.Sum(over[j, h], jump[j, t])
    added = gp.Sum(end[j, h], jump[j, t])
    one_jump = gp.Equation(m, "one_jump", domain=t, description="one jump in each move")
    one_jump[t] = gp.Sum(j, jump[j, t]) == 1
    change = gp.Equation(m, "change", domain=[h, t], description="pegs after a move")
    change[h, t] = peg[h, t] == before - removed + added
    has_peg = gp.Equation(m, "has_peg", domain=[h, t], description="a jump needs pegs")
    has_peg[h, t] = removed <= before
    is_empty = gp.Equation(
        m, "is_empty", domain=[h, t], description="a jump ends in an empty hole"
    )
    is_empty[h, t] = added <= 1 - before

    return gp.Model(
        m,
        "peg_solitaire",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.FEASIBILITY,
    )


def solve(model: gp.Model) -> None:
    # Every solution is good, so the solver should look for one first.
    model.solve(
        solver="CPLEX",
        options=gp.Options(time_limit=3600),
        solver_options={"mipemphasis": 1},
    )


def get_jumps(model: gp.Model) -> list[str]:
    """Return the jumps in their order."""
    jump = model.container["jump"].toDict()
    chosen = {int(move): name for (name, move), value in jump.items() if value > 0.5}
    return [chosen[move] for move in sorted(chosen)]


def main(name: str = "small") -> None:
    model = build_model(load(name))
    solve(model)
    if model.status == gp.ModelStatus.IntegerInfeasible:
        print("There is no way to leave only one peg")
        return
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")
    print("Jumps:", ", ".join(get_jumps(model)))


if __name__ == "__main__":
    main(*sys.argv[1:])
