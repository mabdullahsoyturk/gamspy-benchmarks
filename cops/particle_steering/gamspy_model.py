"""Particle steering: reach a given height and speed as fast as possible."""

import math
import sys

import gamspy as gp

from cops.particle_steering.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=range(data.intervals + 1), description="time points")
    d = gp.Set(m, "d", records=["across", "up"], description="directions")

    # Variables
    duration = gp.Variable(
        m, "duration", type="positive", description="duration of the flight"
    )
    position = gp.Variable(
        m, "position", domain=[i, d], description="position in direction d at time i"
    )
    speed = gp.Variable(
        m, "speed", domain=[i, d], description="speed in direction d at time i"
    )
    angle = gp.Variable(
        m, "angle", domain=i, description="angle of the thrust, 0 is horizontal"
    )
    angle.lo[i] = -math.pi / 2
    angle.up[i] = math.pi / 2

    # The solver starts from a steady climb with a steady increase of the speed.
    share = (gp.Ord(i) - 1) / data.intervals
    duration.l[...] = 1
    position.l[i, "up"] = data.height * share
    speed.l[i, "across"] = data.speed * share

    # The particle is at rest at the start. How far it flies doesn't matter.
    position.fx[i, d].where[i.first] = 0
    speed.fx[i, d].where[i.first] = 0
    position.fx[i, "up"].where[i.last] = data.height
    speed.fx[i, "across"].where[i.last] = data.speed
    speed.fx[i, "up"].where[i.last] = 0

    # Equations
    width = duration / data.intervals

    move = gp.Equation(
        m, "move", domain=[i, d], description="the speed changes the position"
    )
    move[i, d].where[~i.last] = (
        position[i + 1, d]
        == position[i, d] + width * (speed[i, d] + speed[i + 1, d]) / 2
    )

    push_across = gp.Equation(
        m,
        "push_across",
        domain=i,
        description="the thrust changes the horizontal speed",
    )
    push_across[i].where[~i.last] = (
        speed[i + 1, "across"]
        == speed[i, "across"]
        + width * data.thrust * (gp.math.cos(angle[i]) + gp.math.cos(angle[i + 1])) / 2
    )

    push_up = gp.Equation(
        m, "push_up", domain=i, description="the thrust changes the vertical speed"
    )
    push_up[i].where[~i.last] = (
        speed[i + 1, "up"]
        == speed[i, "up"]
        + width * data.thrust * (gp.math.sin(angle[i]) + gp.math.sin(angle[i + 1])) / 2
    )

    return gp.Model(
        m,
        "particle_steering",
        equations=[move, push_across, push_up],
        problem="NLP",
        sense="min",
        objective=duration,
    )


def main(intervals: str = "150") -> None:
    model = build_model(load(intervals))
    model.solve()

    # The solver for this type of model finds local optima.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found for {intervals} intervals: {model.status.name}")

    print(f"{intervals} intervals: the flight takes {model.objective_value:.6g}")
    height = model.container["position"].toDense()[:, 1]
    angle = model.container["angle"].toDense()
    for step in range(0, 11, 2):
        point = step * int(intervals) // 10
        degrees = math.degrees(angle[point])
        share = f"{point / int(intervals):.0%} of the time"
        print(f"{share}: height {height[point]:.4f}, {degrees:.1f}°")


if __name__ == "__main__":
    main(*sys.argv[1:])
