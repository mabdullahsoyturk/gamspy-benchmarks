"""Two-dimensional bin packing: pack rectangles into bins with a small total area."""

import sys
from collections.abc import Iterable

import gamspy as gp

from or_library.two_dimensional_bin_packing.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    bins, items = data.bins, data.items

    # Sets
    b = gp.Set(m, "b", records=bins["bin"], description="bins")
    i = gp.Set(m, "i", records=items["item"], description="items")
    x = gp.Set(m, "x", records=data.x_positions, description="positions along x")
    y = gp.Set(m, "y", records=data.y_positions, description="positions along y")
    u = gp.Alias(m, "u", x)
    v = gp.Alias(m, "v", y)
    covers_x = gp.Set(
        m,
        "covers_x",
        domain=[i, x, u],
        records=find_covered(items["width"], data.x_positions),
        description="item i lies over position u if its left side is at x",
    )
    covers_y = gp.Set(
        m,
        "covers_y",
        domain=[i, y, v],
        records=find_covered(items["height"], data.y_positions),
        description="item i lies over position v if its lower side is at y",
    )

    # Parameters
    bin_width = gp.Parameter(m, "bin_width", domain=b, records=bins[["bin", "width"]])
    bin_height = gp.Parameter(
        m, "bin_height", domain=b, records=bins[["bin", "height"]]
    )
    width = gp.Parameter(m, "width", domain=i, records=items[["item", "width"]])
    height = gp.Parameter(m, "height", domain=i, records=items[["item", "height"]])
    count = gp.Parameter(
        m,
        "count",
        domain=i,
        records=items[["item", "count"]],
        description="number of items i",
    )

    # Which places are possible
    fits = gp.Set(
        m,
        "fits",
        domain=[b, i, x, y],
        description="item i stays in bin b if its lower left corner is at x and y",
    )
    fits[b, i, x, y] = (x.val + width[i] <= bin_width[b]) & (
        y.val + height[i] <= bin_height[b]
    )
    in_bin = gp.Set(
        m, "in_bin", domain=[b, x, y], description="bin b contains position (x, y)"
    )
    in_bin[b, x, y] = (x.val < bin_width[b]) & (y.val < bin_height[b])

    # Variables
    use = gp.Variable(
        m, "use", type="binary", domain=b, description="1 if bin b is used"
    )
    place = gp.Variable(
        m,
        "place",
        type="binary",
        domain=[b, i, x, y],
        description="1 if an item i has its lower left corner at x and y in bin b",
    )

    # Equations
    pack_all = gp.Equation(m, "pack_all", domain=i, description="all items are packed")
    pack_all[i] = gp.Sum(fits[b, i, x, y], place[b, i, x, y]) == count[i]

    no_overlap = gp.Equation(
        m,
        "no_overlap",
        domain=[b, u, v],
        description="at most one item lies over (u, v), and none in an unused bin",
    )
    no_overlap[in_bin[b, u, v]] = (
        gp.Sum(
            fits[b, i, x, y].where[covers_x[i, x, u] & covers_y[i, y, v]],
            place[b, i, x, y],
        )
        <= use[b]
    )

    # This follows from the other constraints, but it helps the solver to see how many
    # bins are needed at least.
    limit_area = gp.Equation(
        m, "limit_area", domain=b, description="the items in a bin aren't too large"
    )
    limit_area[b] = (
        gp.Sum(fits[b, i, x, y], width[i] * height[i] * place[b, i, x, y])
        <= bin_width[b] * bin_height[b] * use[b]
    )

    return gp.Model(
        m,
        "two_dimensional_bin_packing",
        equations=[pack_all, no_overlap, limit_area],
        problem="MIP",
        sense="min",
        objective=gp.Sum(b, bin_width[b] * bin_height[b] * use[b]),
    )


def find_covered(
    sizes: Iterable[int], positions: list[int]
) -> list[tuple[int, int, int]]:
    """List the positions that each item lies over, for each possible start."""
    return [
        (item, start, position)
        for item, size in enumerate(sizes, start=1)
        for start in positions
        for position in positions
        if start <= position < start + size
    ]


def get_places(model: gp.Model) -> list[tuple[int, int, int, int]]:
    """Return the bin, the item and its lower left corner, for each packed item."""
    place = model.container["place"].records
    chosen = place.loc[place["level"] > 0.5, ["b", "i", "x", "y"]].astype(int)
    return list(chosen.itertuples(index=False, name=None))


def main(name: str = "binpacktwo-ngcut1") -> None:
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    places = get_places(model)
    used = sorted({number for number, *_ in places})
    print(f"{name}: {len(used)} bins, total area {model.objective_value:.0f}")
    bins, items = data.bins.set_index("bin"), data.items.set_index("item")
    for number in used:
        print(f"Bin of {bins.width[number]} x {bins.height[number]}:")
        for _, item, x, y in (place for place in places if place[0] == number):
            print(f"  {items.width[item]} x {items.height[item]} at ({x}, {y})")


if __name__ == "__main__":
    main(*sys.argv[1:])
