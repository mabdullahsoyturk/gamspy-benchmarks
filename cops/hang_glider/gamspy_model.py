"""Hang glider: fly as far as possible with the help of rising warm air."""

import sys

import gamspy as gp

from cops.hang_glider.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=range(data.intervals + 1), description="time points")

    # Variables
    duration = gp.Variable(
        m, "duration", type="positive", description="duration of the flight"
    )
    distance = gp.Variable(
        m, "distance", type="positive", domain=i, description="distance at time i"
    )
    height = gp.Variable(m, "height", domain=i, description="height at time i")
    forward = gp.Variable(
        m, "forward", type="positive", domain=i, description="forward speed at time i"
    )
    upward = gp.Variable(m, "upward", domain=i, description="upward speed at time i")
    lift = gp.Variable(
        m,
        "lift",
        type="positive",
        domain=i,
        description="lift coefficient at time i, controlled by the pilot",
    )
    lift.up[i] = data.max_lift

    # The solver starts from a flight that keeps the speed of the start until the end.
    steady = (data.end_height - data.start_height) / data.upward
    share = (gp.Ord(i) - 1) / data.intervals
    duration.l[...] = steady
    distance.l[i] = data.forward * steady * share
    height.l[i] = data.start_height + data.upward * steady * share
    forward.l[i] = data.forward
    upward.l[i] = data.upward
    lift.l[i] = data.max_lift / 2

    distance.fx[i].where[i.first] = 0
    height.fx[i].where[i.first] = data.start_height
    height.fx[i].where[i.last] = data.end_height
    forward.fx[i].where[i.first | i.last] = data.forward
    upward.fx[i].where[i.first | i.last] = data.upward

    # Equations
    def increase(slope):
        """Increase in one interval, from the average of the slopes at its two ends."""
        return duration / data.intervals * (slope(i) + slope(i + 1)) / 2

    def rise(point):
        """Upward speed of the glider compared to the air around it."""
        r = gp.math.sqr(distance[point] / data.radius - 2.5)
        return upward[point] - data.updraft * (1 - r) * gp.math.exp(-r)

    def push(point):
        """Factor of all forces of the air on the glider, divided by its mass."""
        speed = gp.math.sqrt(gp.math.sqr(forward[point]) + gp.math.sqr(rise(point)))
        return data.air * data.wing / (2 * data.mass) * speed

    def drag(point):
        return data.drag + data.lift_drag * gp.math.sqr(lift[point])

    advance = gp.Equation(
        m, "advance", domain=i, description="the forward speed changes the distance"
    )
    advance[i].where[~i.last] = distance[i + 1] == distance[i] + increase(
        lambda point: forward[point]
    )

    climb = gp.Equation(
        m, "climb", domain=i, description="the upward speed changes the height"
    )
    climb[i].where[~i.last] = height[i + 1] == height[i] + increase(
        lambda point: upward[point]
    )

    # The drag slows the glider down, and the lift acts at a right angle to the drag.
    push_forward = gp.Equation(
        m, "push_forward", domain=i, description="the air changes the forward speed"
    )
    push_forward[i].where[~i.last] = forward[i + 1] == forward[i] + increase(
        lambda point: (
            -push(point) * (drag(point) * forward[point] + lift[point] * rise(point))
        )
    )

    push_upward = gp.Equation(
        m,
        "push_upward",
        domain=i,
        description="the air and gravity change the upward speed",
    )
    push_upward[i].where[~i.last] = upward[i + 1] == upward[i] + increase(
        lambda point: (
            push(point) * (lift[point] * forward[point] - drag(point) * rise(point))
            - data.gravity
        )
    )

    return gp.Model(
        m,
        "hang_glider",
        equations=[advance, climb, push_forward, push_upward],
        problem="NLP",
        sense="max",
        objective=gp.Sum(i.where[i.last], distance[i]),
    )


def main(intervals: str = "100") -> None:
    model = build_model(load(intervals))
    model.solve()

    # The solver for this type of model finds local optima.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found for {intervals} intervals: {model.status.name}")

    duration = model.container["duration"].toValue()
    print(f"{intervals} intervals: distance {model.objective_value:.6g}")
    print(f"The flight takes {duration:.4g} seconds")
    distance = model.container["distance"].toDense()
    height = model.container["height"].toDense()
    for step in range(0, 11, 2):
        point = step * int(intervals) // 10
        print(f"distance {distance[point]:.1f}, height {height[point]:.1f}")


if __name__ == "__main__":
    main(*sys.argv[1:])
