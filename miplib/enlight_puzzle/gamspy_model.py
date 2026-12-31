"""Switch all lamps off with the fewest moves."""

import sys

import gamspy as gp
import numpy as np

from miplib.enlight_puzzle.data_loader import load


def build_model(board: np.ndarray) -> gp.Model:
    rows, columns = board.shape
    m = gp.Container()

    # Sets
    r = gp.Set(
        m, "r", records=[f"row-{n}" for n in range(1, rows + 1)], description="rows"
    )
    c = gp.Set(
        m,
        "c",
        records=[f"column-{n}" for n in range(1, columns + 1)],
        description="columns",
    )

    # Parameters
    on = gp.Parameter(
        m,
        "on",
        domain=[r, c],
        records=board.astype(float),
        description="1 if the lamp is on at the start",
    )

    # Variables
    press = gp.Variable(
        m,
        "press",
        type="binary",
        domain=[r, c],
        description="1 if this lamp is pressed",
    )
    half = gp.Variable(
        m,
        "half",
        type="integer",
        domain=[r, c],
        description="half of the number of changes",
    )

    # Equations
    switch_off = gp.Equation(
        m, "switch_off", domain=[r, c], description="the lamp is off at the end"
    )
    # At the border, a lead or lag outside of the board is zero.
    switch_off[r, c] = (
        on[r, c]
        + press[r, c]
        + press[r.lag(1), c]
        + press[r.lead(1), c]
        + press[r, c.lag(1)]
        + press[r, c.lead(1)]
        == 2 * half[r, c]
    )

    return gp.Model(
        m,
        "enlight_puzzle",
        equations=[switch_off],
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum([r, c], press[r, c]),
    )


def solve(model: gp.Model) -> None:
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=0))


def get_moves(model: gp.Model) -> np.ndarray:
    """Return the board with 1 for each lamp that is pressed."""
    return model.container["press"].toDense().round().astype(int)


def main(name: str = "enlight8") -> None:
    model = build_model(load(name))
    solve(model)
    if model.status == gp.ModelStatus.IntegerInfeasible:
        print(f"{name} has no solution")
        return
    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: {model.objective_value:.0f} moves. Press the lamps with a *:")
    for line in get_moves(model):
        print("".join("*" if move else "-" for move in line))


if __name__ == "__main__":
    main(*sys.argv[1:])
