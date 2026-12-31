"""Place sensors that cover a line with the least cost."""

import sys

import gamspy as gp
import pandas as pd

from minlplib.sensor_placement.data_loader import load


def build_model(data: pd.DataFrame) -> gp.Model:
    m = gp.Container()
    # All energy costs are divided by the smallest one, so that the numbers are not too
    # large for the solver.
    scale = data["energy"].min()
    # Each sensor with the previous one that has the same costs, if there is one
    number = data.index.to_series()
    previous = number.groupby([data["fixed"], data["energy"]]).shift().dropna()

    # Sets
    i = gp.Set(m, "i", records=data.index, description="sensors")
    j = gp.Alias(m, "j", i)
    twins = gp.Set(
        m,
        "twins",
        domain=[i, j],
        records=[(first, second) for second, first in previous.items()],
        description="j is the next sensor with the same costs as i",
    )

    # Parameters
    fixed = gp.Parameter(
        m,
        "fixed",
        domain=i,
        records=data["fixed"].reset_index(),
        description="cost of placing a sensor",
    )
    energy = gp.Parameter(
        m,
        "energy",
        domain=i,
        records=(data["energy"] / scale).reset_index(),
        description="cost of the energy if one sensor covers the whole line",
    )

    # Variables
    use = gp.Variable(m, "use", type="binary", domain=i, description="sensor is placed")
    strength = gp.Variable(
        m, "strength", type="positive", description="of all placed sensors"
    )
    total_energy = gp.Variable(
        m, "total_energy", type="positive", description="cost of the energy"
    )

    # Equations
    add_strength = gp.Equation(
        m, "add_strength", description="each sensor adds to the strength"
    )
    add_strength[...] = strength == gp.Sum(i, use[i] / energy[i])
    cover = gp.Equation(m, "cover", description="the sensors cover the whole line")
    cover[...] = total_energy * strength >= 1
    order = gp.Equation(
        m, "order", domain=[i, j], description="use the first one of equal sensors"
    )
    order[twins[i, j]] = use[j] <= use[i]

    # Objective
    return gp.Model(
        m,
        "sensor_placement",
        equations=m.getEquations(),
        problem=gp.Problem.MIQCP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(i, fixed[i] * use[i]) + scale * total_energy,
    )


def solve(model: gp.Model) -> None:
    # With the default tolerance for the constraints, the solver can cover a bit less
    # than the whole line. In large instances, this changes the best cost by 0.0003%.
    model.solve(
        solver="CPLEX",
        options=gp.Options(relative_optimality_gap=1e-6),
        solver_options={"eprhs": 1e-9},
    )


def get_shares(model: gp.Model, data: pd.DataFrame) -> pd.Series:
    """Return the part of the line that each placed sensor covers."""
    use = model.container["use"].toDict()
    placed = [sensor for sensor, value in use.items() if value > 0.5]
    strength = 1 / data["energy"][placed]
    return strength / strength.sum()


def compute_cost(shares: pd.Series, data: pd.DataFrame) -> float:
    placed = data.loc[shares.index]
    return placed["fixed"].sum() + (placed["energy"] * shares**2).sum()


def main() -> None:
    data = load(*sys.argv[1:2])
    model = build_model(data)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    shares = get_shares(model, data)
    print(f"Cost: {compute_cost(shares, data):,.6f}")
    print(f"Sensors: {len(shares)}")
    for sensor, share in shares.items():
        print(f"{sensor} covers {share:.2%}")


if __name__ == "__main__":
    main()
