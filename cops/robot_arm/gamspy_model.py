"""Robot arm: move the arm of a robot to another position as fast as possible."""

import math
import sys

import gamspy as gp

from cops.robot_arm.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=range(data.intervals + 1), description="time points")
    a = gp.Set(m, "a", records=list(data.start), description="axes of movement")

    # Parameters
    start = gp.Parameter(
        m,
        "start",
        domain=a,
        records=list(data.start.items()),
        description="position on axis a at the start",
    )
    end = gp.Parameter(
        m,
        "end",
        domain=a,
        records=list(data.end.items()),
        description="position on axis a at the end",
    )

    # Variables
    duration = gp.Variable(
        m, "duration", type="positive", description="time that the movement takes"
    )
    position = gp.Variable(
        m, "position", domain=[i, a], description="position on axis a at time i"
    )
    speed = gp.Variable(
        m, "speed", domain=[i, a], description="speed on axis a at time i"
    )
    force = gp.Variable(
        m,
        "force",
        domain=[i, a],
        description="force or torque of the motor for axis a at time i",
    )
    position.lo[i, "reach"] = 0
    position.up[i, "reach"] = data.arm
    position.lo[i, "turn"] = -math.pi
    position.up[i, "turn"] = math.pi
    position.lo[i, "tilt"] = 0
    position.up[i, "tilt"] = math.pi
    force.lo[i, a] = -1
    force.up[i, a] = 1

    # The solver starts from a movement that turns faster and faster. Only the start and
    # end are fixed, where the arm stands still.
    share = (gp.Ord(i) - 1) / data.intervals
    duration.l[...] = 1
    position.l[i, a] = start[a] + (end[a] - start[a]) * share**2
    speed.l[i, a] = 2 * (end[a] - start[a]) * share
    position.fx[i, a].where[i.first] = start[a]
    position.fx[i, a].where[i.last] = end[a]
    speed.fx[i, a].where[i.first | i.last] = 0

    # Equations
    def increase(slope):
        """Increase in one interval, from the average of the slopes at its two ends."""
        return duration / data.intervals * (slope(i) + slope(i + 1)) / 2

    def inertia(point):
        """Resistance to tilting the arm: larger if it reaches far out on one side."""
        reach = position[point, "reach"]
        return (reach**3 + (data.arm - reach) ** 3) / 3

    def sine(point):
        return gp.math.sin(position[point, "tilt"])

    move = gp.Equation(
        m, "move", domain=[i, a], description="the speed changes the position"
    )
    move[i, a].where[~i.last] = position[i + 1, a] == position[i, a] + increase(
        lambda point: speed[point, a]
    )

    push_reach = gp.Equation(
        m, "push_reach", domain=i, description="the force changes the speed of reaching"
    )
    push_reach[i].where[~i.last] = speed[i + 1, "reach"] == speed[
        i, "reach"
    ] + increase(lambda point: force[point, "reach"] / data.arm)

    push_turn = gp.Equation(
        m, "push_turn", domain=i, description="the torque changes the speed of turning"
    )
    push_turn[i].where[~i.last] = speed[i + 1, "turn"] == speed[i, "turn"] + increase(
        lambda point: force[point, "turn"] / (inertia(point) * sine(point) ** 2)
    )

    push_tilt = gp.Equation(
        m, "push_tilt", domain=i, description="the torque changes the speed of tilting"
    )
    push_tilt[i].where[~i.last] = speed[i + 1, "tilt"] == speed[i, "tilt"] + increase(
        lambda point: force[point, "tilt"] / inertia(point)
    )

    return gp.Model(
        m,
        "robot_arm",
        equations=[move, push_reach, push_turn, push_tilt],
        problem="NLP",
        sense="min",
        objective=duration,
    )


def main(intervals: str = "100") -> None:
    model = build_model(load(intervals))
    model.solve()

    # The solver for this type of model finds local optima.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found for {intervals} intervals: {model.status.name}")

    print(f"{intervals} intervals: the movement takes {model.objective_value:.6g}")
    position = model.container["position"].toDense()
    for step in range(0, 11, 2):
        point = step * int(intervals) // 10
        reach, turn, tilt = position[point]
        place = f"reach {reach:.4f}, turn {turn:.4f}, tilt {tilt:.4f}"
        print(f"{point / int(intervals):.0%} of the time: {place}")


if __name__ == "__main__":
    main(*sys.argv[1:])
