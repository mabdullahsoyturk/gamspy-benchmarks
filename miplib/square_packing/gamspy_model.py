"""Pack rectangles into the smallest square."""

import sys

import gamspy as gp

from miplib.square_packing.data_loader import load


def build_model(rectangles: list[tuple[int, int]]) -> gp.Model:
    m = gp.Container()
    names = [f"r{number}" for number in range(1, len(rectangles) + 1)]
    largest = find_square(rectangles)

    # Sets
    i = gp.Set(m, "i", records=names, description="rectangles")
    j = gp.Alias(m, "j", i)
    a = gp.Set(m, "a", records=["x", "y"], description="directions")

    # Parameters
    side = gp.Parameter(
        m,
        "side",
        domain=[i, a],
        records=[
            (name, direction, length)
            for name, rectangle in zip(names, rectangles, strict=True)
            for direction, length in zip("xy", rectangle, strict=True)
        ],
        description="width and height",
    )
    other = gp.Parameter(
        m, "other", domain=[i, a], description="width and height after a turn"
    )
    other[i, "x"] = side[i, "y"]
    other[i, "y"] = side[i, "x"]
    area = sum(width * height for width, height in rectangles)

    # Variables
    size = gp.Variable(m, "size", description="side of the square")
    size.lo[...] = area**0.5
    size.up[...] = largest
    position = gp.Variable(
        m,
        "position",
        type="positive",
        domain=[i, a],
        description="lower left corner of the rectangle",
    )
    turn = gp.Variable(
        m, "turn", type="binary", domain=i, description="1 if the rectangle is turned"
    )
    before = gp.Variable(
        m,
        "before",
        type="binary",
        domain=[i, j, a],
        description="1 if i ends before j starts in this direction",
    )

    # Equations
    inside = gp.Equation(
        m, "inside", domain=[i, a], description="rectangles are in the square"
    )
    inside[i, a] = (
        position[i, a] + side[i, a] + (other[i, a] - side[i, a]) * turn[i] <= size
    )
    apart = gp.Equation(
        m, "apart", domain=[i, j], description="two rectangles have a border between"
    )
    apart[i, j].where[i.ord < j.ord] = gp.Sum(a, before[i, j, a] + before[j, i, a]) >= 1
    border = gp.Equation(
        m, "border", domain=[i, j, a], description="i ends before j starts"
    )
    border[i, j, a].where[i.ord != j.ord] = position[i, a] + side[i, a] + (
        other[i, a] - side[i, a]
    ) * turn[i] <= position[j, a] + largest * (1 - before[i, j, a])

    return gp.Model(
        m,
        "square_packing",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=size,
    )


def find_square(rectangles: list[tuple[int, int]]) -> int:
    """Return the side of a square that is large enough, with a simple packing.

    All rectangles lie down. They are sorted by height and fill shelves from left to
    right.
    """
    flat = sorted((min(sides), max(sides)) for sides in rectangles)[::-1]
    side = max(max(sides) for sides in rectangles)
    while True:
        top, used, shelf = 0, side, 0
        for height, width in flat:
            if used + width > side:
                top, used, shelf = top + shelf, 0, height
            used += width
        if top + shelf <= side:
            return side
        side += 1


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # All sides are integers, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def main(number: str = "8") -> None:
    model = build_model(load(number))
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Side of the square: {model.objective_value:.0f}")
    print(f"Lower bound: {model.objective_estimation:.1f}")
    print("Lower left corners of the rectangles:")
    corners = model.container["position"].toDense()
    turned = model.container["turn"].toDense()
    for name, (x, y), turn in zip(
        range(1, len(corners) + 1), corners, turned, strict=True
    ):
        print(f"  {name}: {x:.0f}, {y:.0f}{' (turned)' if turn > 0.5 else ''}")


if __name__ == "__main__":
    main(*sys.argv[1:])
