"""Parabolic boundary control: heat one end of a rod to reach a wanted temperature."""

import sys

import gamspy as gp

DURATION = 1.58
CONTROL_COST = 0.001


def build_model(intervals: int) -> gp.Model:
    """Divide the rod and the time into this number of intervals each."""
    m = gp.Container()
    width = 1 / intervals
    step = DURATION / intervals

    # Sets
    x = gp.Set(m, "x", records=range(intervals + 1), description="points on the rod")
    t = gp.Set(m, "t", records=range(intervals + 1), description="points in time")

    # Parameters
    wanted = gp.Parameter(m, "wanted", domain=x, description="temperature at the end")
    wanted[x] = (1 - gp.math.sqr(x.val * width)) / 2
    share = gp.Parameter(m, "share", domain=x, description="0.5 at both ends, else 1")
    share[x] = 1 - 0.5 * (x.first | x.last)
    guess = gp.Parameter(
        m, "guess", domain=t, description="temperature at the right end"
    )
    guess[t] = 0.5

    # Variables
    y = gp.Variable(m, "y", domain=[t, x], description="temperature")
    y.lo[t, x] = 0
    y.up[t, x] = 1
    y.fx["0", x] = 0
    heat = gp.Variable(m, "heat", domain=t, description="heating at the right end")
    heat.lo[t] = -1
    heat.up[t] = 1

    # Equations
    # The temperature at a point follows the mean of its neighbors. This is the average
    # of the values at both points in time (Crank-Nicolson).
    conduction = gp.Equation(m, "conduction", domain=[t, x], description="in the rod")
    curvature = y[t, x.lag(1)] - 2 * y[t, x] + y[t, x.lead(1)]
    next_curvature = (
        y[t.lead(1), x.lag(1)] - 2 * y[t.lead(1), x] + y[t.lead(1), x.lead(1)]
    )
    conduction[t, x].where[~t.last & ~x.first & ~x.last] = (
        y[t.lead(1), x] - y[t, x]
    ) / step == (curvature + next_curvature) / (2 * width**2)

    # At both ends, the slope comes from the last three points.
    left_end = gp.Equation(m, "left_end", domain=t, description="no heat gets out")
    left_end[t].where[~t.first] = 3 * y[t, "0"] - 4 * y[t, "1"] + y[t, "2"] == 0
    right_end = gp.Equation(m, "right_end", domain=t, description="heating and loss")
    last = y[t, str(intervals)]
    slope = 3 * last - 4 * y[t, str(intervals - 1)] + y[t, str(intervals - 2)]
    # The loss is the squared temperature. This is its tangent at the guess.
    loss = 2 * guess[t] * last - gp.math.sqr(guess[t])
    right_end[t].where[~t.first] = slope / (2 * width) == heat[t] - loss

    # Objective, with the trapezoidal rule for both integrals
    error = gp.Sum(x, share[x] * width * gp.math.sqr(y[str(intervals), x] - wanted[x]))
    effort = gp.Sum(t.where[~t.first], (1 - 0.5 * t.last) * step * gp.math.sqr(heat[t]))
    return gp.Model(
        m,
        "parabolic_boundary_control",
        equations=m.getEquations(),
        problem=gp.Problem.QCP,
        sense=gp.Sense.MIN,
        objective=(error + CONTROL_COST * effort) / 2,
    )


def solve(model: gp.Model, rounds: int = 20) -> None:
    """Solve with the temperatures of the last round as the guess, until they agree."""
    m = model.container
    y, guess = m["y"], m["guess"]
    t, x = y.domain
    last = x.toList()[-1]
    for _ in range(rounds):
        model.solve(solver="CPLEX", solver_options={"qpmethod": 4})  # interior point
        if model.status != gp.ModelStatus.OptimalGlobal:
            return
        change = abs(y.toDense()[:, -1] - guess.toDense()).max()
        if change < 1e-6:
            return
        guess[t] = y.l[t, last]
    raise RuntimeError(f"The temperatures still change after {rounds} rounds")


def main() -> None:
    model = build_model(int(sys.argv[1]) if len(sys.argv) > 1 else 20)
    solve(model)

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Objective: {model.objective_value:.8f}")
    heat = model.container["heat"].toDict()
    for point, value in list(heat.items())[1:]:
        print(
            f"time {int(point) * DURATION / (len(heat) - 1):.3f}: heating {value:.3f}"
        )


if __name__ == "__main__":
    main()
