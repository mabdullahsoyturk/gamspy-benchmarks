"""Spacecraft orientation: turn a spacecraft with little effort and let it stop."""

import sys

import gamspy as gp

from minlplib.spacecraft_orientation.data_loader import Data, load

# The effort is very small, so the model makes it larger for the solver.
SCALE = 1e4

# Turning around an axis changes each part of the orientation by half of the rate times
# another part. The rows are (part, axis, other part, sign).
TURNS = [
    ("0", "1", "1", -1),
    ("0", "2", "2", -1),
    ("0", "3", "3", -1),
    ("1", "1", "0", 1),
    ("1", "2", "3", -1),
    ("1", "3", "2", 1),
    ("2", "1", "3", 1),
    ("2", "2", "0", 1),
    ("2", "3", "1", -1),
    ("3", "1", "2", -1),
    ("3", "2", "1", 1),
    ("3", "3", "0", 1),
]


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    step = data.time / data.steps

    # Sets
    t = gp.Set(m, "t", records=range(data.steps + 1), description="points in time")
    p = gp.Set(m, "p", records=range(4), description="parts of the orientation")
    r = gp.Alias(m, "r", p)
    a = gp.Set(m, "a", domain=p, records=range(1, 4), description="axes")

    # Parameters
    turn = gp.Parameter(
        m, "turn", domain=[p, a, r], records=TURNS, description="signs of the products"
    )
    control = gp.Parameter(
        m,
        "control",
        domain=a,
        records=list(enumerate(data.control, start=1)),
        description="effect of a torque on the turning rate",
    )
    coupling = gp.Parameter(
        m,
        "coupling",
        domain=a,
        records=list(enumerate(data.coupling, start=1)),
        description="effect of the other two turning rates",
    )
    start = gp.Parameter(
        m, "start", domain=p, records=list(enumerate(data.start)), description="first"
    )
    end = gp.Parameter(
        m, "end", domain=p, records=list(enumerate(data.end)), description="last"
    )
    start_rate = gp.Parameter(
        m,
        "start_rate",
        domain=a,
        records=list(enumerate(data.start_rate, start=1)),
        description="first turning rate",
    )

    # Variables
    part = gp.Variable(m, "part", domain=[t, p], description="of the orientation")
    rate = gp.Variable(m, "rate", domain=[t, a], description="how fast it turns")
    torque = gp.Variable(m, "torque", domain=[t, a], description="until the next point")
    done = t.val / data.steps
    part.l[t, p] = start[p] + (end[p] - start[p]) * done
    rate.l[t, a] = start_rate[a] * (1 - done)
    part.fx["0", p] = start[p]
    rate.fx["0", a] = start_rate[a]
    rate.fx[t, a].where[t.last] = 0
    # The length of the orientation never changes, so three parts are enough. For the
    # other one, only the sign matters.
    part.fx[t, a].where[t.last] = end[a]
    part.lo[t, "0"].where[t.last] = 0

    # Equations
    middle_part = (part[t, r] + part[t.lead(1), r]) / 2
    middle_rate = (rate[t, a] + rate[t.lead(1), a]) / 2
    change_part = gp.Equation(
        m, "change_part", domain=[t, p], description="turning changes the orientation"
    )
    change_part[t, p].where[~t.last] = part[t.lead(1), p] == part[
        t, p
    ] + step / 2 * gp.Sum([a, r], turn[p, a, r] * middle_rate * middle_part)
    b = gp.Alias(m, "b", a)
    change_rate = gp.Equation(
        m, "change_rate", domain=[t, a], description="torques change the turning rate"
    )
    others = gp.Product(
        b.where[gp.Ord(b) != gp.Ord(a)], (rate[t, b] + rate[t.lead(1), b]) / 2
    )
    change_rate[t, a].where[~t.last] = rate[t.lead(1), a] == rate[t, a] + step * (
        control[a] * torque[t, a] + coupling[a] * others
    )

    # Objective
    effort = step / 2 * gp.Sum([t, a], gp.math.sqr(torque[t, a]).where[~t.last])
    return gp.Model(
        m,
        "spacecraft_orientation",
        equations=m.getEquations(),
        problem=gp.Problem.NLP,
        sense=gp.Sense.MIN,
        objective=SCALE * effort,
    )


def main() -> None:
    data = load(int(sys.argv[1])) if len(sys.argv) > 1 else load()
    model = build_model(data)
    model.solve(solver="CONOPT")

    # The solver looks for a local optimum.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Effort: {model.objective_value / SCALE:.4e}")
    print("Torque around each axis, times 1,000:")
    torque = model.container["torque"].toDict()
    for point in range(0, data.steps, max(1, data.steps // 10)):
        values = [torque.get((str(point), str(axis)), 0) for axis in (1, 2, 3)]
        print(f"{point:>5}: " + ", ".join(f"{1000 * value:7.4f}" for value in values))


if __name__ == "__main__":
    main()
