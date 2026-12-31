"""Aircraft landing: choose a runway and a landing time for each plane."""

import sys

import gamspy as gp

from or_library.aircraft_landing.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    planes = data.planes

    # Sets
    i = gp.Set(m, "i", records=planes["plane"], description="planes")
    j = gp.Alias(m, "j", i)
    r = gp.Set(m, "r", records=range(1, data.runways + 1), description="runways")
    different = gp.Set(m, "different", domain=[i, j], description="two planes")
    different[i, j] = i.val != j.val

    # Parameters
    def read(column: str, description: str) -> gp.Parameter:
        records = planes[["plane", column]]
        return gp.Parameter(
            m, column, domain=i, records=records, description=description
        )

    earliest = read("earliest", "earliest landing time of plane i")
    target = read("target", "best landing time of plane i")
    latest = read("latest", "latest landing time of plane i")
    early_penalty = read(
        "early_penalty", "cost for each unit of time before the target"
    )
    late_penalty = read("late_penalty", "cost for each unit of time after the target")
    separation = gp.Parameter(
        m,
        "separation",
        domain=[i, j],
        records=data.separations,
        description="time from the landing of i to that of j, if on the same runway",
    )

    # Variables
    time = gp.Variable(m, "time", domain=i, description="landing time of plane i")
    time.lo[i] = earliest[i]
    time.up[i] = latest[i]
    early = gp.Variable(
        m, "early", type="positive", domain=i, description="time before the target"
    )
    late = gp.Variable(
        m, "late", type="positive", domain=i, description="time after the target"
    )
    before = gp.Variable(
        m,
        "before",
        type="binary",
        domain=[i, j],
        description="1 if plane i lands before plane j",
    )
    use = gp.Variable(
        m, "use", type="binary", domain=[i, r], description="1 if i lands on runway r"
    )
    same = gp.Variable(
        m,
        "same",
        type="binary",
        domain=[i, j],
        description="1 if i and j land on the same runway",
    )

    # Equations
    find_deviation = gp.Equation(m, "find_deviation", domain=i)
    find_deviation[i] = time[i] == target[i] - early[i] + late[i]
    one_runway = gp.Equation(m, "one_runway", domain=i)
    one_runway[i] = gp.Sum(r, use[i, r]) == 1
    order = gp.Equation(
        m, "order", domain=[i, j], description="i lands before j, or j before i"
    )
    order[i, j].where[i.val < j.val] = before[i, j] + before[j, i] == 1
    find_same = gp.Equation(
        m,
        "find_same",
        domain=[i, j, r],
        description="same is 1 if i and j both use runway r",
    )
    find_same[different[i, j], r] = same[i, j] >= use[i, r] + use[j, r] - 1
    # If i doesn't land before j, the last term is so large that nothing is required.
    separate = gp.Equation(
        m,
        "separate",
        domain=[i, j],
        description="j lands after i, and late enough if they use the same runway",
    )
    separate[different[i, j]] = time[j] >= time[i] + separation[i, j] * same[i, j] - (
        latest[i] + separation[i, j] - earliest[j]
    ) * (1 - before[i, j])

    return gp.Model(
        m,
        "aircraft_landing",
        equations=[find_deviation, one_runway, order, find_same, separate],
        problem="MIP",
        sense="min",
        objective=gp.Sum(i, early_penalty[i] * early[i] + late_penalty[i] * late[i]),
    )


def get_landings(model: gp.Model) -> dict[int, tuple[int, float]]:
    """Return the runway and the landing time of each plane."""
    time = model.container["time"].toDict()
    use = model.container["use"].toDict()
    runways = {plane: int(runway) for (plane, runway), on in use.items() if on > 0.5}
    return {int(plane): (runways[plane], time[plane]) for plane in runways}


def main(name: str = "airland1-1") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total penalty {model.objective_value:.2f}")
    landings = sorted(get_landings(model).items(), key=lambda landing: landing[1])
    for plane, (runway, time) in landings:
        print(f"Runway {runway}: plane {plane} at {time:.0f}")


if __name__ == "__main__":
    main(*sys.argv[1:])
