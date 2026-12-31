"""Assortment: choose a few types of stock rectangles and cut all pieces from them."""

import sys

import gamspy as gp

from or_library.assortment.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.pieces["piece"], description="pieces")
    s = gp.Set(
        m, "s", records=data.stock["rectangle"], description="types of stock rectangles"
    )
    p = gp.Set(m, "p", records=data.plates, description="plate sizes")
    k = gp.Set(m, "k", records=data.cuts["cut"], description="possible cuts")
    starts_as = gp.Set(
        m,
        "starts_as",
        domain=[s, p],
        records=data.first_plates,
        description="stock rectangle s is plate p before the first cut",
    )
    divides = gp.Set(
        m,
        "divides",
        domain=[k, p],
        records=data.cuts,
        description="cut k divides plate p",
    )
    fits = gp.Set(
        m,
        "fits",
        domain=[p, i],
        records=data.fits,
        description="piece i fits on plate p",
    )

    # Parameters
    stock_area = data.stock["length"] * data.stock["width"]
    stock_cost = gp.Parameter(
        m,
        "stock_cost",
        domain=s,
        records=data.stock[["rectangle"]].assign(
            cost=data.stock["fixed_cost"] + data.waste_cost * stock_area
        ),
        description="cost of a stock rectangle s if its whole area is wasted",
    )
    piece_area = data.pieces["length"] * data.pieces["width"]
    piece_value = gp.Parameter(
        m,
        "piece_value",
        domain=i,
        records=data.pieces[["piece"]].assign(
            value=data.pieces["value"] + data.waste_cost * piece_area
        ),
        description="value of piece i, plus the cost of wasting its area",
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
    parts = gp.Parameter(
        m,
        "parts",
        domain=[k, p],
        records=data.parts,
        description="number of plates p that cut k gives",
    )

    # Variables
    use_type = gp.Variable(
        m,
        "use_type",
        type="binary",
        domain=s,
        description="1 if stock rectangles of type s are used",
    )
    use = gp.Variable(
        m,
        "use",
        type="integer",
        domain=s,
        description="number of stock rectangles of type s",
    )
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
    ) <= gp.Sum(starts_as[s, p], use[s]) + gp.Sum(k, parts[k, p] * cut[k])

    at_least = gp.Equation(m, "at_least", domain=i, description="enough of piece i")
    at_least[i] = gp.Sum(fits[p, i], take[p, i]) >= lowest[i]
    at_most = gp.Equation(m, "at_most", domain=i, description="not too many of piece i")
    at_most[i] = gp.Sum(fits[p, i], take[p, i]) <= highest[i]

    few_types = gp.Equation(
        m, "few_types", description="only a few types of stock rectangles are used"
    )
    few_types[...] = gp.Sum(s, use_type[s]) <= data.max_types

    # No solution needs more stock rectangles than pieces.
    most = int(data.pieces["max"].sum())
    link_types = gp.Equation(
        m, "link_types", domain=s, description="only chosen types can be used"
    )
    link_types[s] = use[s] <= most * use_type[s]

    # Objective: the cost of the stock rectangles, minus what the pieces are worth
    total_cost = gp.Sum(s, stock_cost[s] * use[s]) - gp.Sum(
        fits[p, i], piece_value[i] * take[p, i]
    )

    return gp.Model(
        m,
        "assortment",
        equations=[use_plates, at_least, at_most, few_types, link_types],
        problem="MIP",
        sense="min",
        objective=total_cost,
    )


def get_stock(model: gp.Model) -> dict[int, int]:
    """Return how many stock rectangles of each type are used."""
    use = model.container["use"].records
    used = use[use["level"] > 0.5]
    return dict(
        zip(used["s"].astype(int), used["level"].round().astype(int), strict=True)
    )


def main(name: str = "assort10") -> None:
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total cost {model.objective_value:.0f}")
    sizes = data.stock.set_index("rectangle")
    for rectangle, count in get_stock(model).items():
        length, width = sizes.loc[rectangle, ["length", "width"]]
        print(f"Stock rectangle {rectangle} ({length} x {width}): {count}")


if __name__ == "__main__":
    main(*sys.argv[1:])
