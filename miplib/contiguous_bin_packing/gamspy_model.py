"""Cut items into strips, and place them with the smallest height."""

import sys

import gamspy as gp

from miplib.contiguous_bin_packing.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    items = {f"i{number}": item for number, item in enumerate(data.items, start=1)}

    # Sets
    i = gp.Set(m, "i", records=list(items), description="items")
    j = gp.Set(m, "j", records=range(1, data.width + 1), description="columns")
    k = gp.Alias(m, "k", j)

    # Parameters
    width = gp.Parameter(
        m,
        "width",
        domain=i,
        records=[(name, item[0]) for name, item in items.items()],
        description="width of the item",
    )
    height = gp.Parameter(
        m,
        "height",
        domain=i,
        records=[(name, item[1]) for name, item in items.items()],
        description="height of the item",
    )

    # Variables
    start = gp.Variable(
        m,
        "start",
        type="binary",
        domain=[i, j],
        description="1 if the item starts in this column",
    )
    top = gp.Variable(m, "top", description="height of the highest column")

    # Equations
    place = gp.Equation(m, "place", domain=i, description="each item has a place")
    place[i] = gp.Sum(j.where[j.ord <= data.width - width[i] + 1], start[i, j]) == 1
    load_ = gp.Equation(m, "load", domain=j, description="height of the column")
    load_[j] = (
        gp.Sum(
            gp.Domain(i, k).where[
                (k.ord <= data.width - width[i] + 1)
                & (k.ord <= j.ord)
                & (k.ord > j.ord - width[i])
            ],
            height[i] * start[i, k],
        )
        <= top
    )

    return gp.Model(
        m,
        "contiguous_bin_packing",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=top,
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The best value is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def main(name: str = "cl_01_020_01") -> None:
    data = load(name)
    model = build_model(data)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Height: {model.objective_value:.0f}")
    print(f"Lower bound: {model.objective_estimation:.1f}")
    start = model.container["start"].records
    chosen = start[start["level"] > 0.5]
    for item, column in chosen.iloc[:, :2].to_numpy():
        width, height = data.items[int(item[1:]) - 1]
        last = int(column) + width - 1
        print(f"  item {item[1:]}: columns {column} to {last}, height {height}")


if __name__ == "__main__":
    main(*sys.argv[1:])
