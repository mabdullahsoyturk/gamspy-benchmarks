"""Constrained guillotine cutting: cut a limited number of each piece from one plate."""

import sys

import gamspy as gp

from or_library.constrained_guillotine_cutting.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.pieces["piece"], description="pieces")
    p = gp.Set(m, "p", records=data.cuts.plates, description="plate sizes")
    k = gp.Set(m, "k", records=data.cuts.cuts["cut"], description="possible cuts")
    divides = gp.Set(
        m,
        "divides",
        domain=[k, p],
        records=data.cuts.cuts,
        description="cut k divides plate p",
    )
    fits = gp.Set(
        m,
        "fits",
        domain=[p, i],
        records=data.cuts.fits,
        description="piece i fits on plate p",
    )

    # Parameters
    value = gp.Parameter(
        m,
        "value",
        domain=i,
        records=data.pieces[["piece", "value"]],
        description="value of piece i",
    )
    limit = gp.Parameter(
        m,
        "limit",
        domain=i,
        records=data.pieces[["piece", "limit"]],
        description="how many pieces i can be cut at most",
    )
    parts = gp.Parameter(
        m,
        "parts",
        domain=[k, p],
        records=data.cuts.parts,
        description="number of plates p that cut k gives",
    )
    stock = gp.Parameter(
        m,
        "stock",
        domain=p,
        records=[(data.cuts.stock, 1)],
        description="number of plates p at the start",
    )

    # Variables
    cut = gp.Variable(
        m, "cut", type="integer", domain=k, description="how often cut k is made"
    )
    take = gp.Variable(
        m,
        "take",
        type="integer",
        domain=[p, i],
        description="number of plates p that become a piece i",
    )

    # Equations
    use_plates = gp.Equation(
        m,
        "use_plates",
        domain=p,
        description="plates p are used at most as often as there are plates p",
    )
    use_plates[p] = gp.Sum(fits[p, i], take[p, i]) + gp.Sum(
        divides[k, p], cut[k]
    ) <= stock[p] + gp.Sum(k, parts[k, p] * cut[k])

    within_limit = gp.Equation(
        m, "within_limit", domain=i, description="not too many of piece i"
    )
    within_limit[i] = gp.Sum(fits[p, i], take[p, i]) <= limit[i]

    # Objective
    total_value = gp.Sum(fits[p, i], value[i] * take[p, i])

    return gp.Model(
        m,
        "guillotine_cutting",
        equations=[use_plates, within_limit],
        problem="MIP",
        sense="max",
        objective=total_value,
    )


def get_pieces(model: gp.Model) -> dict[int, int]:
    """Return how many of each piece are cut."""
    take = model.container["take"].records
    taken = take[take["level"] > 0.5].astype({"i": int})
    return taken.groupby("i")["level"].sum().round().astype(int).to_dict()


def main(name: str = "cgcut1") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total value {model.objective_value:.0f}")
    for piece, count in get_pieces(model).items():
        print(f"Piece {piece}: {count}")


if __name__ == "__main__":
    main(*sys.argv[1:])
