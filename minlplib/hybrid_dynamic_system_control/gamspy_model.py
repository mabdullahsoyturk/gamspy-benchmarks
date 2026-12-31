"""Hybrid dynamic system: follow a state that gets slower when it crosses zero."""

import sys

import gamspy as gp

START = -2
DURATION = 2
TARGET = 5 / 3
LARGEST = 2  # absolute value of the state
STEPS = 10


def build_model(change: float = 0) -> gp.Model:
    """Each step can be longer or shorter than the average by the share `change`."""
    m = gp.Container()
    average = DURATION / STEPS

    # Sets
    t = gp.Set(m, "t", records=range(STEPS + 1), description="points in time")

    # Variables
    x = gp.Variable(m, "x", domain=t, description="state")
    x.lo[t] = -LARGEST
    x.up[t] = LARGEST
    x.fx["0"] = START
    above = gp.Variable(
        m,
        "above",
        type="binary",
        domain=t,
        description="1 if the state is above 0 in the step before t, 0 if it is below",
    )
    length = gp.Variable(m, "length", domain=t, description="of the step before t")
    length.lo[t] = (1 - change) * average
    length.up[t] = (1 + change) * average
    length.l[t] = average

    # Equations, all for the step before t
    follow = gp.Equation(
        m, "follow", domain=t, description="the speed is 3 below 0 and 1 above"
    )
    follow[t].where[~t.first] = x[t] == x[t.lag(1)] + length[t] * (3 - 2 * above[t])
    end_above = gp.Equation(m, "end_above", domain=t)
    end_above[t].where[~t.first] = x[t] >= -LARGEST * (1 - above[t])
    end_below = gp.Equation(m, "end_below", domain=t)
    end_below[t].where[~t.first] = x[t] <= LARGEST * above[t]
    equations = [follow, end_above, end_below]
    if change:
        # The lengths can be chosen so that the state is 0 between two steps.
        start_above = gp.Equation(m, "start_above", domain=t)
        start_above[t].where[~t.first] = x[t.lag(1)] >= -LARGEST * (1 - above[t])
        start_below = gp.Equation(m, "start_below", domain=t)
        start_below[t].where[~t.first] = x[t.lag(1)] <= LARGEST * above[t]
        whole_time = gp.Equation(m, "whole_time")
        whole_time[...] = gp.Sum(t.where[~t.first], length[t]) == DURATION
        equations += [start_above, start_below, whole_time]

    # Objective
    miss = gp.math.sqr(x[str(STEPS)] - TARGET)
    size = gp.Sum(t.where[~t.first], length[t] * gp.math.sqr(x[t]))
    return gp.Model(
        m,
        "hybrid_dynamic_system_control",
        equations=equations,
        problem=gp.Problem.MINLP,
        sense=gp.Sense.MIN,
        objective=miss + size,
    )


def solve(model: gp.Model) -> None:
    model.solve(options=gp.Options(relative_optimality_gap=0))


def main() -> None:
    model = build_model(float(sys.argv[1]) if len(sys.argv) > 1 else 0)
    solve(model)

    if model.status != gp.ModelStatus.Integer:
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Objective: {model.objective_value:.5f}")
    m = model.container
    time = 0
    for length, x in zip(m["length"].toDense()[1:], m["x"].toDense()[1:], strict=True):
        time += length
        print(f"time {time:.3f}: state {x:.3f}")


if __name__ == "__main__":
    main()
