"""Spring control: bring a mass on a spring back to rest as fast as possible."""

import sys

import gamspy as gp

from minlplib.spring_control.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    step = data.time / data.steps

    # Sets
    t = gp.Set(m, "t", records=range(data.steps + 1), description="points in time")

    # Variables
    position = gp.Variable(m, "position", domain=t, description="0 if it is at rest")
    speed = gp.Variable(m, "speed", domain=t, description="of the mass")
    force = gp.Variable(m, "force", domain=t, description="until the next point")
    speed.lo[t] = data.least_speed
    speed.l[t] = data.least_speed
    force.lo[t] = -data.most_force
    force.up[t] = data.most_force
    position.fx["0"] = data.start
    speed.fx["0"] = 0
    speed.fx[t].where[t.last] = 0

    # Equations
    move = gp.Equation(m, "move", domain=t, description="the speed moves the mass")
    move[t.lead(1)] = position[t.lead(1)] == position[t] + step * speed[t]
    speed_up = gp.Equation(m, "speed_up", domain=t, description="forces on the mass")
    speed_up[t.lead(1)] = speed[t.lead(1)] == speed[t] + step * (
        force[t] - data.spring * position[t] - data.damping * gp.math.sqr(speed[t])
    )

    # Objective
    return gp.Model(
        m,
        "spring_control",
        equations=m.getEquations(),
        problem=gp.Problem.QCP,
        sense=gp.Sense.MIN,
        objective=step / 2 * gp.Sum(t, gp.math.sqr(position[t])),
    )


def main() -> None:
    model = build_model(load(int(sys.argv[1]) if len(sys.argv) > 1 else 40))
    model.solve(solver="CONOPT")

    # The solver looks for a local optimum.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Objective: {model.objective_value:.4f}")
    m = model.container
    position, speed, force = (
        m[name].toDict() for name in ("position", "speed", "force")
    )
    for point in position:
        print(
            f"{point:>4}: position {position[point]:7.3f}, "
            f"speed {speed[point]:6.3f}, force {force[point]:6.3f}"
        )


if __name__ == "__main__":
    main()
