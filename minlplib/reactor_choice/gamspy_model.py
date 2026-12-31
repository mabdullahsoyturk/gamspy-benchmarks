"""Reactor choice: which reactors a chemical plant needs for its products."""

import sys

import gamspy as gp

from minlplib.reactor_choice.data_loader import Data, load


def build_model(data: Data, intervals: int = 40) -> gp.Model:
    m = gp.Container()
    most_batches = int(data.week // data.batch_time)

    # Sets
    r = gp.Set(m, "r", records=range(1, len(data.volumes) + 1), description="reactors")
    p = gp.Set(m, "p", records=range(1, len(data.demand) + 1), description="products")
    n = gp.Set(
        m, "n", records=range(1, most_batches + 1), description="numbers of batches"
    )
    # The names of the points differ from all other names. This keeps them in order,
    # which matters for the neighbors in the special ordered set.
    k = gp.Set(
        m,
        "k",
        records=[f"point-{number}" for number in range(intervals + 1)],
        description="points of the cost curve",
    )

    # Parameters
    smallest = gp.Parameter(
        m,
        "smallest",
        domain=r,
        records=[(i, low) for i, (low, _) in enumerate(data.volumes, start=1)],
        description="smallest volume of reactor r",
    )
    largest = gp.Parameter(
        m,
        "largest",
        domain=r,
        records=[(i, high) for i, (_, high) in enumerate(data.volumes, start=1)],
        description="largest volume of reactor r",
    )
    demand = gp.Parameter(
        m,
        "demand",
        domain=p,
        records=list(enumerate(data.demand, start=1)),
        description="demand for product p in a week",
    )
    point = gp.Parameter(m, "point", domain=[r, k], description="volume at point k")
    point[r, k] = smallest[r] + (largest[r] - smallest[r]) * (gp.Ord(k) - 1) / intervals

    # Even the smallest batches must not add up to more than the largest surplus.
    most_amount = (1 + data.most_surplus) * demand[p]
    possible = gp.Set(
        m, "possible", domain=[r, p, n], description="possible numbers of batches"
    )
    possible[r, p, n] = data.least_filling * smallest[r] * n.val <= most_amount

    # Variables
    buy = gp.Variable(
        m, "buy", type="binary", domain=r, description="1 if reactor r is bought"
    )
    volume = gp.Variable(
        m, "volume", type="positive", domain=r, description="volume of reactor r"
    )
    weight = gp.Variable(
        m,
        "weight",
        type="sos2",
        domain=[r, k],
        description="place of the volume between two neighboring points",
    )
    run = gp.Variable(
        m,
        "run",
        type="binary",
        domain=[r, p, n],
        description="1 if reactor r makes n batches of product p",
    )
    size = gp.Variable(
        m,
        "size",
        type="positive",
        domain=[r, p, n],
        description="volume of reactor r if it makes n batches of p, otherwise 0",
    )

    # Equations
    bought = gp.Equation(
        m, "bought", domain=r, description="only a reactor that is bought has a volume"
    )
    bought[r] = gp.Sum(k, weight[r, k]) == buy[r]

    volume_between = gp.Equation(
        m, "volume_between", domain=r, description="the volume is between the points"
    )
    volume_between[r] = volume[r] == gp.Sum(k, point[r, k] * weight[r, k])

    week = gp.Equation(m, "week", domain=r, description="the batches fit into a week")
    week[r] = (
        gp.Sum(gp.Domain(p, n).where[possible[r, p, n]], n.val * run[r, p, n])
        <= most_batches * buy[r]
    )

    chosen = gp.Sum(n.where[possible[r, p, n]], run[r, p, n])
    one_number = gp.Equation(
        m, "one_number", domain=[r, p], description="at most one number of batches"
    )
    one_number[r, p] = chosen <= buy[r]

    # The next four constraints make the size the product of the volume and a binary
    # variable.
    size_max = gp.Equation(
        m, "size_max", domain=[r, p, n], description="only the chosen number counts"
    )
    size_max[r, p, n].where[possible[r, p, n]] = (
        size[r, p, n] <= largest[r] * run[r, p, n]
    )
    size_min = gp.Equation(
        m, "size_min", domain=[r, p, n], description="the chosen number counts"
    )
    size_min[r, p, n].where[possible[r, p, n]] = (
        size[r, p, n] >= smallest[r] * run[r, p, n]
    )
    total_size = gp.Sum(n.where[possible[r, p, n]], size[r, p, n])
    size_volume = gp.Equation(
        m, "size_volume", domain=[r, p], description="the size is at most the volume"
    )
    size_volume[r, p] = total_size <= volume[r]
    volume_size = gp.Equation(
        m, "volume_size", domain=[r, p], description="the size isn't below the volume"
    )
    volume_size[r, p] = volume[r] - total_size <= largest[r] * (buy[r] - chosen)

    full_batches = gp.Sum(
        gp.Domain(r, n).where[possible[r, p, n]], n.val * size[r, p, n]
    )
    enough = gp.Equation(
        m, "enough", domain=p, description="full batches cover the demand"
    )
    enough[p] = full_batches >= demand[p]
    surplus = gp.Equation(
        m, "surplus", domain=p, description="the least batches aren't too much"
    )
    surplus[p] = data.least_filling * full_batches <= most_amount

    point_cost = (data.volume_cost * point[r, k]) ** data.scale_exponent
    return gp.Model(
        m,
        "reactor_choice",
        equations=m.getEquations(),
        problem="MIP",
        sense="min",
        objective=gp.Sum(r, data.reactor_cost * buy[r])
        + gp.Sum([r, k], point_cost * weight[r, k]),
    )


def solve(model: gp.Model, time_limit: float = 1800) -> None:
    options = gp.Options(relative_optimality_gap=0, time_limit=time_limit)
    model.solve(solver="cplex", options=options)


def get_volumes(model: gp.Model) -> list[float]:
    """Return the volumes of the reactors that are bought."""
    volumes = model.container["volume"].toDict()
    buy = model.container["buy"].toDict()
    return [volumes[reactor] for reactor in volumes if buy[reactor] > 0.5]


def get_cost(data: Data, volumes: list[float]) -> float:
    """Return the exact cost of reactors with these volumes."""
    return sum(
        data.reactor_cost + (data.volume_cost * volume) ** data.scale_exponent
        for volume in volumes
    )


def main(name: str = "kport20") -> None:
    data = load(name)
    model = build_model(data)
    solve(model)

    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    volumes = get_volumes(model)
    print(f"Cost per week: {get_cost(data, volumes):.6g} thousand euros")
    print(f"No solution costs less than {model.objective_estimation:.6g}")
    print(f"Volumes: {', '.join(f'{volume:.6g}' for volume in volumes)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
