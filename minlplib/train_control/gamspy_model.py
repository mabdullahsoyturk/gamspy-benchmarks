"""Train control: reach the end of a track in time with little energy."""

import sys

import gamspy as gp

from minlplib.train_control.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    step = data.time / data.steps
    end = str(data.steps)

    # Sets
    t = gp.Set(m, "t", records=range(data.steps + 1), description="points in time")

    # Variables
    position = gp.Variable(m, "position", domain=t, description="of the train")
    speed = gp.Variable(m, "speed", domain=t, description="of the train")
    engine = gp.Variable(
        m, "engine", type="positive", domain=t, description="force of the engine"
    )
    brake = gp.Variable(
        m, "brake", type="positive", domain=t, description="force of the brakes"
    )
    engine.up[t] = data.most_power
    brake.up[t] = data.most_braking
    position.l[t] = data.length * t.val / data.steps
    speed.l[t] = data.length / data.steps
    position.fx["0"] = 0
    position.fx[end] = data.length
    speed.fx["0"] = 0
    speed.fx[end] = 0
    # The train starts at full power and stops with full brakes.
    engine.fx["0"] = data.most_power
    engine.fx[end] = 0
    brake.fx["0"] = 0
    brake.fx[end] = data.most_braking

    # Equations
    constant, linear, square = data.drag

    def faster(point: gp.Set) -> gp.Expression:
        """Return how fast the speed changes at a point in time."""
        drag = constant + linear * speed[point] + square * gp.math.sqr(speed[point])
        return engine[point] - brake[point] - drag

    move = gp.Equation(m, "move", domain=t, description="the speed moves the train")
    move[t.lead(1)] = position[t.lead(1)] - position[t] == (
        step / 2 * (speed[t] + speed[t.lead(1)])
    )
    speed_up = gp.Equation(m, "speed_up", domain=t, description="forces on the train")
    speed_up[t.lead(1)] = speed[t.lead(1)] - speed[t] == (
        step / 2 * (faster(t) + faster(t.lead(1)))
    )

    # Objective
    return gp.Model(
        m,
        "train_control",
        equations=m.getEquations(),
        problem=gp.Problem.QCP,
        sense=gp.Sense.MIN,
        objective=step * gp.Sum(t, engine[t] * speed[t]),
    )


def main() -> None:
    model = build_model(load(int(sys.argv[1]) if len(sys.argv) > 1 else 100))
    model.solve(solver="CONOPT")

    # The solver looks for a local optimum.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Energy: {model.objective_value:.5f}")
    m = model.container
    position, speed, engine, brake = (
        m[name].toDict() for name in ("position", "speed", "engine", "brake")
    )
    for point in position:
        print(
            f"{point:>4}: position {position[point]:.3f}, speed {speed[point]:.3f}, "
            f"engine {engine[point]:6.3f}, brake {brake[point]:.3f}"
        )


if __name__ == "__main__":
    main()
