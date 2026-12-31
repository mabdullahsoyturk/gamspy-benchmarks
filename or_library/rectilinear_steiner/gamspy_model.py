"""Rectilinear Steiner: connect points with horizontal and vertical lines."""

import sys

import gamspy as gp

from or_library.rectilinear_steiner.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(
        m, "i", records=data.corners["corner"], description="corners of the grid"
    )
    j = gp.Alias(m, "j", i)
    piece = gp.Set(
        m,
        "piece",
        domain=[i, j],
        records=data.pieces[["start", "end"]],
        description="lines between two corners that are next to each other",
    )
    k = gp.Set(
        m,
        "k",
        domain=i,
        records=data.terminals[1:],
        description="corners with a given point, but not the first one",
    )

    # Parameters
    length = gp.Parameter(
        m,
        "length",
        domain=[i, j],
        records=data.pieces,
        description="length of the piece from i to j",
    )
    first, *others = data.terminals
    balance = gp.Parameter(
        m,
        "balance",
        domain=[k, i],
        records=[(end, first, 1) for end in others]
        + [(end, end, -1) for end in others],
        description="1 at the start of the way to k, -1 at its end, 0 between",
    )

    # Variables
    use = gp.Variable(
        m,
        "use",
        type="binary",
        domain=[i, j],
        description="1 if the network has the piece from i to j",
    )
    way = gp.Variable(
        m,
        "way",
        type="positive",
        domain=[k, i, j],
        description="1 if the way from the first point to k goes from i to j",
    )

    # Equations
    follow_way = gp.Equation(
        m,
        "follow_way",
        domain=[k, i],
        description="the way leads from the first point to k",
    )
    follow_way[k, i] = (
        gp.Sum(piece[i, j], way[k, i, j]) - gp.Sum(piece[j, i], way[k, j, i])
        == balance[k, i]
    )
    use_piece = gp.Equation(
        m,
        "use_piece",
        domain=[k, i, j],
        description="ways only go over pieces of the network",
    )
    use_piece[k, piece[i, j]] = way[k, i, j] <= use[i, j]

    return gp.Model(
        m,
        "rectilinear_tree",
        equations=[follow_way, use_piece],
        problem="MIP",
        sense="min",
        objective=gp.Sum(piece[i, j], length[i, j] * use[i, j]),
    )


def get_pieces(model: gp.Model) -> list[tuple[int, int]]:
    """Return the used pieces of the grid. Each leads away from the first point."""
    used = model.container["use"].toDict()
    return [(int(i), int(j)) for (i, j), value in used.items() if value > 0.5]


def main(name: str = "estein1-9") -> None:
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total length {model.objective_value:.6f}")
    spots = {k: f"({x:g}, {y:g})" for k, x, y in data.corners.itertuples(index=False)}
    print("Lines from one corner of the grid to the next:")
    for start, end in get_pieces(model):
        print(f"  {spots[start]} to {spots[end]}")


if __name__ == "__main__":
    main(*sys.argv[1:])
