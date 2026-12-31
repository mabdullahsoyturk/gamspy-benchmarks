"""Strip packing: pack rectangles into a strip and use as little height as possible."""

import sys
from collections.abc import Iterable

import gamspy as gp

from or_library.strip_packing.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    shapes = data.shapes

    # Sets
    i = gp.Set(m, "i", records=data.items["item"], description="items")
    s = gp.Set(
        m, "s", records=shapes["shape"], description="shapes: items, turned or not"
    )
    x = gp.Set(m, "x", records=range(data.strip_width), description="columns")
    y = gp.Set(m, "y", records=range(data.max_height), description="rows")
    u = gp.Alias(m, "u", x)
    v = gp.Alias(m, "v", y)
    shape_of = gp.Set(
        m,
        "shape_of",
        domain=[s, i],
        records=shapes[["shape", "item"]],
        description="shape s is a way to turn item i",
    )
    covers_x = gp.Set(
        m,
        "covers_x",
        domain=[s, x, u],
        records=find_covered(shapes["width"], data.strip_width),
        description="shape s lies over column u if its left side is at x",
    )
    covers_y = gp.Set(
        m,
        "covers_y",
        domain=[s, y, v],
        records=find_covered(shapes["height"], data.max_height),
        description="shape s lies over row v if its lower side is at y",
    )
    # A shape that stays within the strip lies at least over its own position.
    fits = gp.Set(
        m, "fits", domain=[s, x, y], description="shape s can be placed at x and y"
    )
    fits[s, x, y] = covers_x[s, x, x] & covers_y[s, y, y]

    # Parameters
    count = gp.Parameter(
        m, "count", domain=i, records=data.items, description="number of items i"
    )
    top = gp.Parameter(
        m,
        "top",
        domain=[s, y],
        description="height of the upper side of shape s if its lower side is at y",
    )
    shape_height = gp.Parameter(
        m,
        "shape_height",
        domain=s,
        records=shapes[["shape", "height"]],
        description="height of shape s",
    )
    # Ord(y) would be wrong here: it follows the order in which the container first saw
    # the labels, and the numbers of the items came before 0.
    top[s, y] = y.val + shape_height[s]

    # Variables
    place = gp.Variable(
        m,
        "place",
        type="binary",
        domain=[s, x, y],
        description="1 if a shape s has its lower left corner at x and y",
    )
    height = gp.Variable(m, "height", description="used height of the strip")
    # The items can't take less height than their total area needs.
    height.lo[...] = data.lowest_height
    height.up[...] = data.max_height

    # Equations
    pack_all = gp.Equation(m, "pack_all", domain=i, description="all items are packed")
    pack_all[i] = (
        gp.Sum((shape_of[s, i], x, y), place[s, x, y].where[fits[s, x, y]]) == count[i]
    )

    # Both constraints look at one square of the strip, in column u and row v.
    no_overlap = gp.Equation(
        m, "no_overlap", domain=[u, v], description="at most one item lies over (u, v)"
    )
    no_overlap[u, v] = (
        gp.Sum(
            fits[s, x, y].where[covers_x[s, x, u] & covers_y[s, y, v]], place[s, x, y]
        )
        <= 1
    )
    below_height = gp.Equation(
        m,
        "below_height",
        domain=[u, v],
        description="the item over (u, v) stays below the used height",
    )
    below_height[u, v] = (
        gp.Sum(
            fits[s, x, y].where[covers_x[s, x, u] & covers_y[s, y, v]],
            top[s, y] * place[s, x, y],
        )
        <= height
    )

    return gp.Model(
        m,
        "strip_packing",
        equations=[pack_all, no_overlap, below_height],
        problem="MIP",
        sense="min",
        objective=height,
    )


def find_covered(sizes: Iterable[int], limit: int) -> list[tuple[int, int, int]]:
    """List the columns (or rows) that each shape lies over, for each possible start."""
    return [
        (shape, start, start + offset)
        for shape, size in enumerate(sizes, start=1)
        for start in range(limit - size + 1)
        for offset in range(size)
    ]


def get_places(model: gp.Model) -> list[tuple[int, int, int]]:
    """Return the shape of each item and the position of its lower left corner."""
    place = model.container["place"].records
    chosen = place.loc[place["level"] > 0.5, ["s", "x", "y"]].astype(int)
    return list(chosen.itertuples(index=False, name=None))


def main(name: str = "strip1-C1P1") -> None:
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: height {model.objective_value:.0f}")
    shapes = data.shapes.set_index("shape")
    for shape, x, y in get_places(model):
        width, height = shapes.loc[shape, ["width", "height"]]
        print(f"Item of {width} x {height} at ({x}, {y})")


if __name__ == "__main__":
    main(*sys.argv[1:])
