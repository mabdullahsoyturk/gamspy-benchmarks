"""Cascading tanks: move the valves so that the water soon has the wanted level."""

import sys

import gamspy as gp

TANKS = 3
STEPS = 20
DURATION = 180  # seconds
CHANGE = 0.2  # a step can be longer or shorter than the average by this share
AREA = 2  # of a tank
INLET = 0.5  # height of the inlet of a tank
VALVE = 0.1  # flow for an opening of 1 and a level difference of 1
OPENING = (0.25, 1.25)  # least and largest opening of a valve
LEVEL = (0.05, 1)  # least and largest level of the water
START = 0.1  # level at the start
WANTED = 0.75  # level


def build_model() -> gp.Model:
    m = gp.Container()
    average = DURATION / STEPS

    # Sets
    v = gp.Set(
        m, "v", records=range(TANKS + 1), description="valves, 0 is before tank 1"
    )
    i = gp.Set(
        m,
        "i",
        domain=v,
        records=range(1, TANKS + 1),
        description="tanks, each with the valve behind it",
    )
    t = gp.Set(m, "t", records=range(STEPS + 1), description="points in time")
    last_tank = str(TANKS)

    # Variables
    level = gp.Variable(m, "level", domain=[v, t], description="of the water")
    level.lo[i, t] = LEVEL[0]
    level.up[i, t] = LEVEL[1]
    level.fx[i, "0"] = START
    level.fx[i, str(STEPS)] = WANTED
    opening = gp.Variable(m, "opening", domain=[v, t], description="of the valve")
    opening.lo[v, t] = OPENING[0]
    opening.up[v, t] = OPENING[1]
    flow = gp.Variable(m, "flow", domain=[v, t], description="through the valve")
    drop = gp.Variable(
        m, "drop", domain=[v, t], description="level difference at the valve"
    )
    # A small number instead of 0, because the square root has no slope at 0.
    drop.lo[i, t] = 1e-6
    length = gp.Variable(m, "length", domain=t, description="of the step before t")
    length.lo[t] = (1 - CHANGE) * average
    length.up[t] = (1 + CHANGE) * average
    high = gp.Variable(
        m,
        "high",
        type="binary",
        domain=[v, t],
        description="1 if the water is above the inlet in the step before t",
    )

    # Equations, all for the step before t
    step = ~t.first
    balance = gp.Equation(
        m, "balance", domain=[v, t], description="the flows change the level"
    )
    balance[i[v], t].where[step] = AREA * (level[v, t] - level[v, t.lag(1)]) == length[
        t
    ] * (flow[v.lag(1), t] - flow[v, t])
    fill = gp.Equation(m, "fill", domain=t, description="flow into the first tank")
    fill[t].where[step] = flow["0", t] == VALVE * opening["0", t]
    empty = gp.Equation(m, "empty", domain=[v, t], description="flow out of a tank")
    empty[i[v], t].where[step] = flow[v, t] == VALVE * opening[v, t] * gp.math.sqrt(
        drop[v, t]
    )

    # Water above the inlet of the next tank pushes back.
    push_back = gp.Equation(m, "push_back", domain=[v, t])
    push_back[i[v], t].where[step & ~v.last] = (
        drop[v, t] == level[v, t] - (level[v.lead(1), t] - INLET) * high[v.lead(1), t]
    )
    free_flow = gp.Equation(
        m, "free_flow", domain=t, description="behind the last tank"
    )
    free_flow[t].where[step] = drop[last_tank, t] == level[last_tank, t]

    # The water only crosses the inlet between two steps. So its levels at the start and
    # at the end of the step are on the same side. No level is more than 1 away from it.
    has_inlet = i[v] & step & (gp.Ord(v) > 2)
    before = level[v, t.lag(1)] - INLET
    after = level[v, t] - INLET
    end_above = gp.Equation(m, "end_above", domain=[v, t])
    end_above[v, t].where[has_inlet] = after >= high[v, t] - 1
    end_below = gp.Equation(m, "end_below", domain=[v, t])
    end_below[v, t].where[has_inlet] = after <= high[v, t]
    start_above = gp.Equation(m, "start_above", domain=[v, t])
    start_above[v, t].where[has_inlet] = before >= high[v, t] - 1
    start_below = gp.Equation(m, "start_below", domain=[v, t])
    start_below[v, t].where[has_inlet] = before <= high[v, t]

    whole_time = gp.Equation(m, "whole_time")
    whole_time[...] = gp.Sum(t.where[step], length[t]) == DURATION

    # Start values, in the middle between two extremes
    level.l[i, t] = (START + WANTED) / 2
    opening.l[v, t] = 1
    flow.l[v, t] = VALVE
    drop.l[i, t] = (START + WANTED) / 2
    length.l[t] = average

    return gp.Model(
        m,
        "cascading_tanks",
        equations=m.getEquations(),
        problem=gp.Problem.MINLP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(
            gp.Domain(i, t).where[step],
            length[t] * gp.math.sqr(level[i, t] - WANTED),
        ),
    )


def solve(model: gp.Model) -> None:
    model.solve(options=gp.Options(relative_optimality_gap=0))


def main() -> None:
    model = build_model()
    solve(model)

    if model.status != gp.ModelStatus.Integer:
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Sum of squared differences over time: {model.objective_value:.5f}")
    m = model.container
    levels = m["level"].toDense()[1:].T
    time = 0
    for length, row in zip(m["length"].toDense()[1:], levels[1:], strict=True):
        time += length
        print(f"{time:5.1f} s: levels {', '.join(f'{level:.3f}' for level in row)}")


if __name__ == "__main__":
    main()
