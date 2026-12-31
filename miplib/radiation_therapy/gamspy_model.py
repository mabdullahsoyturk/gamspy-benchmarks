"""Split a matrix of radiation doses into beam shapes."""

import sys

import gamspy as gp
import numpy as np

from miplib.radiation_therapy.data_loader import load


def build_model(doses: np.ndarray) -> gp.Model:
    m = gp.Container()
    rows, columns = doses.shape

    # Sets
    i = gp.Set(m, "i", records=range(1, rows + 1), description="rows")
    j = gp.Set(m, "j", records=range(1, columns + 1), description="columns")
    t = gp.Set(
        m, "t", records=range(1, int(doses.max()) + 1), description="times of a shape"
    )

    # Parameters
    dose = gp.Parameter(m, "dose", domain=[i, j], records=doses)

    # Variables
    shapes = gp.Variable(
        m,
        "shapes",
        type="integer",
        domain=t,
        description="number of shapes that are used for this time",
    )
    open_shapes = gp.Variable(
        m,
        "open_shapes",
        type="integer",
        domain=[i, j, t],
        description="how many of them are open at this field",
    )
    opening = gp.Variable(
        m,
        "opening",
        type="positive",
        domain=[i, j, t],
        description="how many of them have their left end here",
    )
    time = gp.Variable(m, "time", description="total time")
    count = gp.Variable(m, "count", description="number of shapes")

    # Equations
    exact = gp.Equation(m, "exact", domain=[i, j], description="dose of a field")
    exact[i, j] = gp.Sum(t, t.val * open_shapes[i, j, t]) == dose[i, j]
    left = gp.Equation(m, "left", domain=[i, j, t], description="left ends of shapes")
    left[i, j, t] = (
        opening[i, j, t] >= open_shapes[i, j, t] - open_shapes[i, j.lag(1), t]
    )
    enough = gp.Equation(
        m, "enough", domain=[i, t], description="a shape is open once in a row"
    )
    enough[i, t] = gp.Sum(j, opening[i, j, t]) <= shapes[t]
    total_time = gp.Equation(m, "total_time", description="total time")
    total_time[...] = time == gp.Sum(t, t.val * shapes[t])
    total_count = gp.Equation(m, "total_count", description="number of shapes")
    total_count[...] = count == gp.Sum(t, shapes[t])

    return gp.Model(
        m,
        "radiation_therapy",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        # One more unit of time costs more than one shape for each field.
        objective=(rows * columns + 1) * time + count,
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The best value is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def get_shapes(model: gp.Model) -> list[tuple[int, np.ndarray]]:
    """Return the time of each shape, and a matrix with a 1 for its open fields."""
    m = model.container
    open_shapes = m["open_shapes"].toDense().round().astype(int)
    result = []
    for t, number in enumerate(m["shapes"].toDense().round().astype(int)):
        found = np.zeros((number, *open_shapes.shape[:2]), dtype=int)
        for i, row in enumerate(open_shapes[:, :, t]):
            # Close the shapes in the order in which they were opened.
            changes = np.diff(row, prepend=0, append=0)
            starts = np.repeat(np.arange(len(changes)), np.maximum(changes, 0))
            ends = np.repeat(np.arange(len(changes)), np.maximum(-changes, 0))
            for shape, (start, end) in enumerate(zip(starts, ends, strict=True)):
                found[shape, i, start:end] = 1
        result += [(t + 1, shape) for shape in found]
    return result


def main(name: str = "i6-7") -> None:
    model = build_model(load(name))
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    m = model.container
    print(f"Objective value: {model.objective_value:.0f}")
    print(f"Lower bound: {model.objective_estimation:.1f}")
    print(f"Total time: {m['time'].toValue():.0f}")
    print(f"Shapes: {m['count'].toValue():.0f}")
    for time, shape in get_shapes(model):
        print(f"\nTime {time}")
        print("\n".join("".join("-#"[field] for field in row) for row in shape))


if __name__ == "__main__":
    main(*sys.argv[1:])
