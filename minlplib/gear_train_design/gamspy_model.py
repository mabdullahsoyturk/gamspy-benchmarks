"""Gear train design: choose the teeth of four gears to get a given gear ratio."""

import math
import sys

import gamspy as gp

from minlplib.gear_train_design.data_loader import Data, load

GEARS = ["driving 1", "driving 2", "driven 1", "driven 2"]


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    g = gp.Set(m, "g", records=GEARS, description="gears")
    n = gp.Set(
        m,
        "n",
        records=range(data.min_teeth, data.max_teeth + 1),
        description="numbers of teeth",
    )

    # Parameters
    side = gp.Parameter(
        m,
        "side",
        domain=g,
        records=[(gear, 1 if "driving" in gear else -1) for gear in GEARS],
        description="1 for a driving gear, and -1 for a driven one",
    )

    # Variables
    choose = gp.Variable(
        m,
        "choose",
        type="binary",
        domain=[g, n],
        description="1 if gear g has n teeth",
    )
    too_high = gp.Variable(
        m, "too_high", type="positive", description="error if the ratio is too high"
    )
    too_low = gp.Variable(
        m, "too_low", type="positive", description="error if the ratio is too low"
    )

    # Equations
    one_number = gp.Equation(
        m, "one_number", domain=g, description="each gear has one number of teeth"
    )
    one_number[g] = gp.Sum(n, choose[g, n]) == 1

    # The logarithm turns the products and the quotient of the gear ratio into sums. The
    # factor 10,000 keeps the small errors well above the tolerances of the solver.
    log_ratio = gp.Sum([g, n], side[g] * gp.math.log(n.val) * choose[g, n])
    error = gp.Equation(m, "error", description="error of the gear ratio")
    error[...] = 10_000 * (log_ratio - math.log(data.ratio)) == too_high - too_low

    return gp.Model(
        m,
        "gear_train_design",
        equations=[one_number, error],
        problem="MIP",
        sense="min",
        objective=too_high + too_low,
    )


def solve(model: gp.Model) -> None:
    # With the default tolerances, a choice of 0.99999 is accepted as 1. That could
    # change the ratio by more than the error that we want to find.
    model.solve(
        solver="cplex",
        options=gp.Options(relative_optimality_gap=0),
        solver_options={"epint": 0, "eprhs": 1e-9},
    )


def get_teeth(model: gp.Model) -> list[int]:
    """Return the number of teeth of each gear."""
    chosen = model.container["choose"].toDict()
    return [
        next(int(n) for (g, n), x in chosen.items() if g == gear and x > 0.5)
        for gear in GEARS
    ]


def main() -> None:
    data = load()
    model = build_model(data)
    solve(model)
    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"Not solved to optimality: {model.status.name}")

    a, b, c, d = get_teeth(model)
    ratio = (a * b) / (c * d)
    print(f"Teeth: {a} and {b} drive {c} and {d}")
    print(f"Gear ratio: {ratio:.9f}, which is off by {abs(ratio - data.ratio):.3g}")


if __name__ == "__main__":
    main()
