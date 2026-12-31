"""Fill a grid so that each number is the size of its region."""

import sys

import gamspy as gp
import numpy as np

from miplib.fillomino.data_loader import load

Cell = tuple[int, int]


def get_neighbors(clues: np.ndarray) -> dict[Cell, set[Cell]]:
    cells = set(np.ndindex(clues.shape))
    return {
        (row, column): cells
        & {(row - 1, column), (row + 1, column), (row, column - 1), (row, column + 1)}
        for row, column in cells
    }


def get_regions(clues: np.ndarray, largest: int = 9) -> list[list[Cell]]:
    """Return all regions that agree with the given numbers."""
    neighbors = get_neighbors(clues)

    def get_border(region: frozenset[Cell]) -> set[Cell]:
        return set.union(*(neighbors[cell] for cell in region)) - region

    regions = []
    current = {frozenset([cell]) for cell in neighbors}
    for size in range(1, largest + 1):
        bigger = set()
        for region in current:
            given = {clues[cell] for cell in region} - {0}
            border = get_border(region)
            if given <= {size} and size not in {clues[cell] for cell in border}:
                regions.append(sorted(region))
            for cell in border:
                numbers = given | {clues[cell]} - {0}
                # The region has only one number, and it is large enough.
                if len(numbers) <= 1 and min(numbers, default=largest) > size:
                    bigger.add(region | {cell})
        current = bigger
    return sorted(regions)


def build_model(clues: np.ndarray) -> gp.Model:
    m = gp.Container()
    regions = get_regions(clues)
    neighbors = get_neighbors(clues)

    def get_name(cell: Cell) -> str:
        return f"r{cell[0] + 1}c{cell[1] + 1}"

    # Sets
    i = gp.Set(m, "i", records=map(get_name, sorted(neighbors)), description="cells")
    j = gp.Alias(m, "j", i)
    r = gp.Set(
        m,
        "r",
        records=[f"region-{number}" for number in range(1, len(regions) + 1)],
        description="possible regions",
    )
    k = gp.Set(
        m, "k", records=sorted({len(region) for region in regions}), description="sizes"
    )
    has = gp.Set(
        m,
        "has",
        domain=[r, i],
        records=[
            (f"region-{number}", get_name(cell))
            for number, region in enumerate(regions, start=1)
            for cell in region
        ],
        description="cells of a region",
    )
    size = gp.Set(
        m,
        "size",
        domain=[r, k],
        records=[
            (f"region-{number}", len(region))
            for number, region in enumerate(regions, start=1)
        ],
        description="size of a region",
    )
    pair = gp.Set(
        m,
        "pair",
        domain=[i, j],
        records=[
            (get_name(cell), get_name(other))
            for cell in neighbors
            for other in neighbors[cell]
            if cell < other
        ],
        description="cells next to each other",
    )

    # Variables
    choose = gp.Variable(
        m,
        "choose",
        type="binary",
        domain=r,
        description="1 if the solution has this region",
    )

    # Equations
    once = gp.Equation(m, "once", domain=i, description="each cell is in one region")
    once[i] = gp.Sum(has[r, i], choose[r]) == 1
    apart = gp.Equation(
        m,
        "apart",
        domain=[i, j, k],
        description="regions next to each other have different sizes",
    )
    apart[pair[i, j], k] = (
        gp.Sum(size[r, k].where[has[r, i] & ~has[r, j]], choose[r])
        + gp.Sum(size[r, k].where[has[r, j] & ~has[r, i]], choose[r])
        <= 1
    )

    return gp.Model(
        m,
        "fillomino",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        # Any solution is right. This one has the fewest regions.
        objective=gp.Sum(r, choose[r]),
    )


def solve(model: gp.Model) -> None:
    # The number of regions is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(absolute_optimality_gap=0.99, relative_optimality_gap=0)
    model.solve(solver="CPLEX", options=options)


def get_numbers(model: gp.Model, clues: np.ndarray) -> np.ndarray:
    """Return the number of each cell."""
    result = np.zeros_like(clues)
    chosen = model.container["choose"].toDense() > 0.5
    for region, use in zip(get_regions(clues), chosen, strict=True):
        if use:
            result[tuple(zip(*region, strict=True))] += len(region)
    return result


def main(name: str = "7x7_0") -> None:
    clues = load(name)
    model = build_model(clues)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Regions: {model.objective_value:.0f}")
    for row in get_numbers(model, clues):
        print(" ".join(map(str, row)))


if __name__ == "__main__":
    main(*sys.argv[1:])
