"""Particle control: push a particle far away, but let it be slow at the end."""

import sys

import gamspy as gp

from minlplib.particle_control.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    last = data.steps + 1
    step = 1 / data.steps

    # Sets
    t = gp.Set(m, "t", records=range(last + 1), description="points in time")
    x = gp.Set(m, "x", records=["x", "y"], description="axes")

    # Variables
    position = gp.Variable(m, "position", domain=[t, x], description="of the particle")
    speed = gp.Variable(m, "speed", domain=[t, x], description="of the particle")
    force = gp.Variable(m, "force", domain=[t, x], description="until the next point")
    position.fx["0", x] = 0
    speed.fx["0", "x"] = data.speed
    speed.fx["0", "y"] = 0

    # Equations
    move = gp.Equation(m, "move", domain=[t, x], description="speed and force move it")
    move[t.lead(1), x] = position[t.lead(1), x] == (
        position[t, x] + step * speed[t, x] + step**2 / 2 * force[t, x]
    )
    speed_up = gp.Equation(
        m, "speed_up", domain=[t, x], description="the force changes the speed"
    )
    speed_up[t.lead(1), x] = speed[t.lead(1), x] == speed[t, x] + step * force[t, x]
    limit = gp.Equation(m, "limit", domain=t, description="the force is at most 1")
    limit[t].where[~t.last] = gp.Sum(x, gp.math.sqr(force[t, x])) <= 1

    # Objective
    end = str(last)
    return gp.Model(
        m,
        "particle_control",
        equations=m.getEquations(),
        problem=gp.Problem.QCP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(
            x,
            data.penalty * gp.math.sqr(speed[end, x]) - gp.math.sqr(position[end, x]),
        ),
    )


def main() -> None:
    model = build_model(load(int(sys.argv[1]) if len(sys.argv) > 1 else 10))
    model.solve(solver="CONOPT")

    # The solver looks for a local optimum.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Objective: {model.objective_value:.5f}")
    for name in ("position", "speed", "force"):
        print(f"{name.capitalize()}:")
        print(model.container[name].pivot().round(4).to_string())


if __name__ == "__main__":
    main()
