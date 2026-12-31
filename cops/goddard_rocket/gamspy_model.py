"""Goddard rocket: control the thrust of a rocket to reach the highest altitude."""

import sys

import gamspy as gp

from cops.goddard_rocket.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=range(data.intervals + 1), description="time points")

    # Variables
    duration = gp.Variable(
        m, "duration", type="positive", description="duration of the flight"
    )
    altitude = gp.Variable(
        m, "altitude", domain=i, description="distance from the center of the earth"
    )
    speed = gp.Variable(
        m, "speed", type="positive", domain=i, description="upward speed at time i"
    )
    mass = gp.Variable(m, "mass", domain=i, description="mass with fuel at time i")
    thrust = gp.Variable(
        m, "thrust", type="positive", domain=i, description="thrust at time i"
    )
    altitude.lo[i] = data.ground
    mass.lo[i] = data.empty
    mass.up[i] = data.full
    thrust.up[i] = data.max_thrust

    # The solver starts from half of the thrust and a steady loss of mass.
    share = (gp.Ord(i) - 1) / data.intervals
    duration.l[...] = 1
    altitude.l[i] = data.ground
    speed.l[i] = share * (1 - share)
    mass.l[i] = data.full - (data.full - data.empty) * share
    thrust.l[i] = data.max_thrust / 2

    altitude.fx[i].where[i.first] = data.ground
    speed.fx[i].where[i.first] = 0
    mass.fx[i].where[i.first] = data.full
    mass.fx[i].where[i.last] = data.empty

    # Equations
    def increase(slope):
        """Increase in one interval, from the average of the slopes at its two ends."""
        return duration / data.intervals * (slope(i) + slope(i + 1)) / 2

    def acceleration(point):
        height = (altitude[point] - data.ground) / data.ground
        drag = data.drag * gp.math.sqr(speed[point])
        drag *= gp.math.exp(-data.thinning * height)
        gravity = data.gravity * gp.math.sqr(data.ground / altitude[point])
        return (thrust[point] - drag) / mass[point] - gravity

    climb = gp.Equation(
        m, "climb", domain=i, description="the speed changes the altitude"
    )
    climb[i].where[~i.last] = altitude[i + 1] == altitude[i] + increase(
        lambda point: speed[point]
    )

    push = gp.Equation(m, "push", domain=i, description="the forces change the speed")
    push[i].where[~i.last] = speed[i + 1] == speed[i] + increase(acceleration)

    burn = gp.Equation(m, "burn", domain=i, description="the thrust uses up fuel")
    burn[i].where[~i.last] = mass[i + 1] == mass[i] - increase(
        lambda point: thrust[point] / data.exhaust
    )

    return gp.Model(
        m,
        "goddard_rocket",
        equations=[climb, push, burn],
        problem="NLP",
        sense="max",
        objective=gp.Sum(i.where[i.last], altitude[i]),
    )


def main(intervals: str = "200") -> None:
    model = build_model(load(intervals))
    model.solve()

    # The solver for this type of model finds local optima.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found for {intervals} intervals: {model.status.name}")

    print(f"{intervals} intervals: highest altitude {model.objective_value:.6g}")
    container = model.container
    names = ["altitude", "speed", "mass", "thrust"]
    values = [container[name].toDense() for name in names]
    for step in range(11):
        point = step * int(intervals) // 10
        state = ", ".join(
            f"{n} {v[point]:.4f}" for n, v in zip(names, values, strict=True)
        )
        print(f"{point / int(intervals):.0%} of the time: {state}")


if __name__ == "__main__":
    main(*sys.argv[1:])
