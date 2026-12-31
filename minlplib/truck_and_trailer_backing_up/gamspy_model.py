"""Truck and trailer: back up to a given place on the shortest way."""

import sys
from dataclasses import replace

import gamspy as gp
import numpy as np

from minlplib.truck_and_trailer_backing_up.data_loader import Data, load

# The model with these steps is solved first, and its solution is the start for more.
COARSE = 100
# First guess for the length of the way
GUESS = 5


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    sin, cos = gp.math.sin, gp.math.cos

    # Sets
    t = gp.Set(m, "t", records=range(data.steps + 1), description="points on the way")
    s = gp.Set(m, "s", records=list(data.start), description="parts of the state")

    # Parameters
    start = gp.Parameter(
        m, "start", domain=s, records=list(data.start.items()), description="state"
    )
    end = gp.Parameter(
        m, "end", domain=s, records=list(data.end.items()), description="state"
    )

    # Variables
    state = gp.Variable(
        m, "state", domain=[t, s], description="of the truck and the trailer"
    )
    steering = gp.Variable(m, "steering", domain=t, description="of the truck")
    length = gp.Variable(m, "length", type="positive", description="of the whole way")
    steering.lo[t] = -data.most_steering
    steering.up[t] = data.most_steering
    state.fx[t, s].where[t.first] = start[s]
    state.fx[t, s].where[t.last] = end[s]

    # Equations. Each step uses the average change at its two ends.
    n = t.lead(1)
    half = length / data.steps / 2
    turn = gp.Equation(m, "turn", domain=t, description="steering turns the truck")
    turn[t].where[~t.last] = state[n, "direction"] - state[t, "direction"] == half * (
        steering[n] + steering[t]
    )
    bend = gp.Equation(m, "bend", domain=t, description="angle of truck and trailer")
    bend[t].where[~t.last] = state[n, "bend"] - state[t, "bend"] == half * (
        steering[n] - sin(state[n, "bend"]) + steering[t] - sin(state[t, "bend"])
    )
    move_x = gp.Equation(m, "move_x", domain=t, description="the way goes on")
    move_x[t].where[~t.last] = state[n, "x"] - state[t, "x"] == half * (
        cos(state[n, "direction"]) + cos(state[t, "direction"])
    )
    move_y = gp.Equation(m, "move_y", domain=t, description="the way goes on")
    move_y[t].where[~t.last] = state[n, "y"] - state[t, "y"] == half * (
        sin(state[n, "direction"]) + sin(state[t, "direction"])
    )

    # Objective
    changes = gp.Sum(t.where[~t.last], gp.math.sqr(steering[n] - steering[t]))
    return gp.Model(
        m,
        "truck_and_trailer_backing_up",
        equations=m.getEquations(),
        problem=gp.Problem.NLP,
        sense=gp.Sense.MIN,
        objective=length + data.smoothing * changes * data.steps / length,
    )


def solve(data: Data) -> gp.Model:
    """Solve the model with few steps first, and then with all of them."""
    model = None
    for steps in sorted({min(COARSE, data.steps), data.steps}):
        new = build_model(replace(data, steps=steps))
        m = new.container
        share = np.linspace(0, 1, steps + 1)
        if model is None:
            # This is the first guess of the source.
            state = np.zeros((steps + 1, len(data.start)))
            names = list(data.start)
            state[:, [names.index("x"), names.index("y")]] = share[:, None]
            steering, length = data.most_steering * (1 - 2 * share), GUESS
        else:
            old = np.linspace(0, 1, model.container["t"].number_records)
            values = model.container["state"].toDense()
            state = np.stack([np.interp(share, old, row) for row in values.T], axis=1)
            steering = np.interp(share, old, model.container["steering"].toDense())
            length = model.container["length"].toValue()
        t, s = m["t"], m["s"]
        first_state = gp.Parameter(m, "first_state", domain=[t, s], records=state)
        first_steering = gp.Parameter(m, "first_steering", domain=t, records=steering)
        m["state"].l[t, s].where[~t.first & ~t.last] = first_state[t, s]
        m["steering"].l[t] = first_steering[t]
        m["length"].l[...] = length
        new.solve(solver="CONOPT")
        if new.status != gp.ModelStatus.OptimalLocal:
            sys.exit(f"No solution found: {new.status.name}")
        model = new
    return model


def main() -> None:
    steps = [int(number) for number in sys.argv[1:2]]
    data = load(*steps)
    model = solve(data)

    m = model.container
    print(f"Length of the way: {m['length'].toValue():.5f}")
    state, steering = m["state"].toDense(), m["steering"].toDense()
    for step in range(0, data.steps + 1, max(data.steps // 10, 1)):
        direction, bend, x, y = state[step]
        print(
            f"Step {step}: at ({x:.3f}, {y:.3f}), direction {direction:.3f}, "
            f"bend {bend:.3f}, steering {steering[step]:.3f}"
        )


if __name__ == "__main__":
    main()
