"""Constrained non-guillotine cutting: cut rectangular pieces from one large plate."""

import sys

import gamspy as gp
import pandas as pd

from or_library.constrained_non_guillotine_cutting.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.pieces["piece"], description="pieces")
    x = gp.Set(m, "x", records=data.x_positions, description="x positions")
    y = gp.Set(m, "y", records=data.y_positions, description="y positions")
    u = gp.Alias(m, "u", x)
    v = gp.Alias(m, "v", y)
    covers_x = gp.Set(
        m,
        "covers_x",
        domain=[i, x, u],
        records=find_covered(data.pieces["length"], data.x_positions, data.length),
        description="piece i lies over u if its left side is at x",
    )
    covers_y = gp.Set(
        m,
        "covers_y",
        domain=[i, y, v],
        records=find_covered(data.pieces["width"], data.y_positions, data.width),
        description="piece i lies over v if its lower side is at y",
    )
    # A piece that stays within the plate lies at least over its own position.
    fits = gp.Set(
        m, "fits", domain=[i, x, y], description="piece i can be placed at x and y"
    )
    fits[i, x, y] = covers_x[i, x, x] & covers_y[i, y, y]

    # Parameters
    value = gp.Parameter(
        m,
        "value",
        domain=i,
        records=data.pieces[["piece", "value"]],
        description="value of piece i",
    )
    lowest = gp.Parameter(
        m,
        "lowest",
        domain=i,
        records=data.pieces[["piece", "min"]],
        description="how many pieces i must be cut at least",
    )
    highest = gp.Parameter(
        m,
        "highest",
        domain=i,
        records=data.pieces[["piece", "max"]],
        description="how many pieces i can be cut at most",
    )

    # Variables
    place = gp.Variable(
        m,
        "place",
        type="binary",
        domain=[i, x, y],
        description="1 if a piece i has its lower left corner at x and y",
    )

    # Equations
    no_overlap = gp.Equation(
        m, "no_overlap", domain=[u, v], description="at most one piece lies over (u, v)"
    )
    no_overlap[u, v] = (
        gp.Sum(
            fits[i, x, y].where[covers_x[i, x, u] & covers_y[i, y, v]], place[i, x, y]
        )
        <= 1
    )
    at_least = gp.Equation(m, "at_least", domain=i, description="enough of piece i")
    at_least[i] = gp.Sum(fits[i, x, y], place[i, x, y]) >= lowest[i]
    at_most = gp.Equation(m, "at_most", domain=i, description="not too many of piece i")
    at_most[i] = gp.Sum(fits[i, x, y], place[i, x, y]) <= highest[i]

    # Objective
    total_value = gp.Sum(fits[i, x, y], value[i] * place[i, x, y])

    return gp.Model(
        m,
        "non_guillotine_cutting",
        equations=[no_overlap, at_least, at_most],
        problem="MIP",
        sense="max",
        objective=total_value,
    )


def find_covered(
    sizes: pd.Series, positions: list[int], limit: int
) -> list[tuple[int, int, int]]:
    """List the positions that each piece lies over, for each possible start."""
    return [
        (piece, start, other)
        for piece, size in enumerate(sizes, start=1)
        for start in positions
        if start + size <= limit
        for other in positions
        if start <= other < start + size
    ]


def get_places(model: gp.Model) -> list[tuple[int, int, int]]:
    """Return each piece that is cut, with the position of its lower left corner."""
    place = model.container["place"].records
    chosen = place.loc[place["level"] > 0.5, ["i", "x", "y"]].astype(int)
    return list(chosen.itertuples(index=False, name=None))


def main(name: str = "ngcutap-9") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total value {model.objective_value:.0f}")
    for piece, x, y in get_places(model):
        print(f"Piece {piece} at ({x}, {y})")


if __name__ == "__main__":
    main(*sys.argv[1:])
