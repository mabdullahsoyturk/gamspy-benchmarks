"""Give periods to the lectures of a university, without clashes for the students."""

import sys

import gamspy as gp
import pandas as pd

from miplib.curriculum_timetabling.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    courses = data.courses
    slots = pd.DataFrame(
        [
            (f"d{day}p{period}", f"d{day}")
            for day in range(data.days)
            for period in range(data.periods)
        ],
        columns=["period", "day"],
    )
    sizes = courses["students"]
    # Between two of these numbers of students, no room or course has its size.
    levels = sorted({*data.rooms, *sizes})
    seats = pd.DataFrame({"level": levels[:-1], "next": levels[1:]})
    seats["rooms"] = [sum(room > level for room in data.rooms) for level in levels[:-1]]
    courses_above = [(sizes > level).sum() for level in levels[:-1]]
    # The other levels always have enough rooms.
    seats = seats[seats["rooms"] < courses_above]

    # Sets
    c = gp.Set(m, "c", records=courses.index.tolist(), description="courses")
    d = gp.Set(m, "d", records=slots["day"].unique(), description="days")
    p = gp.Set(m, "p", records=slots["period"], description="periods of the week")
    of_day = gp.Set(
        m,
        "of_day",
        domain=[d, p],
        records=slots[["day", "period"]],
        description="periods of the day",
    )
    r = gp.Alias(m, "r", p)
    next_to = gp.Set(
        m,
        "next_to",
        domain=[p, r],
        records=[
            (f"d{day}p{one}", f"d{day}p{two}")
            for day in range(data.days)
            for one in range(data.periods)
            for two in (one - 1, one + 1)
            if 0 <= two < data.periods
        ],
        description="the period directly before or after on the same day",
    )
    can = gp.Set(m, "can", domain=[c, p], description="possible periods")
    never = gp.Set(
        m,
        "never",
        domain=[c, p],
        records=[(name, f"d{day}p{period}") for name, day, period in data.unavailable],
        description="periods that the course can't have",
    )
    can[c, p] = ~never[c, p]
    k = gp.Set(m, "k", records=courses["teacher"].unique(), description="teachers")
    teach = gp.Set(
        m,
        "teach",
        domain=[k, c],
        records=courses.reset_index()[["teacher", "course"]],
        description="courses of the teacher",
    )
    q = gp.Set(m, "q", records=list(data.curricula), description="curricula")
    of = gp.Set(
        m,
        "of",
        domain=[q, c],
        records=[
            (name, one) for name, group in data.curricula.items() for one in group
        ],
        description="courses of the curriculum",
    )
    s = gp.Set(m, "s", records=seats["level"], description="numbers of students")

    # Parameters
    lectures = gp.Parameter(
        m,
        "lectures",
        domain=c,
        records=courses["lectures"].reset_index(),
        description="lectures of the course in a week",
    )
    fewest_days = gp.Parameter(
        m,
        "fewest_days",
        domain=c,
        records=courses["days"].reset_index(),
        description="wanted number of days with a lecture",
    )
    rooms = gp.Parameter(
        m,
        "rooms",
        domain=s,
        records=seats[["level", "rooms"]],
        description="rooms for more students than this",
    )
    step = gp.Parameter(
        m,
        "step",
        domain=s,
        records=(seats["next"] - seats["level"])
        .to_frame("step")
        .assign(level=seats["level"])[["level", "step"]],
        description="students up to the next number",
    )
    large = gp.Set(
        m,
        "large",
        domain=[s, c],
        records=[
            (level, name)
            for level in seats["level"]
            for name, students in sizes.items()
            if students > level
        ],
        description="courses with more students than this",
    )

    # Variables
    x = gp.Variable(
        m,
        "x",
        type="binary",
        domain=[c, p],
        description="1 if the course has a lecture in the period",
    )
    use = gp.Variable(
        m,
        "use",
        type="binary",
        domain=[c, d],
        description="1 if the course has a lecture on the day",
    )
    missing_days = gp.Variable(
        m,
        "missing_days",
        type="positive",
        domain=c,
        description="days that the course has too few",
    )
    alone = gp.Variable(
        m,
        "alone",
        type="positive",
        domain=[q, p],
        description="1 for a lecture without another one directly before or after",
    )
    too_large = gp.Variable(
        m,
        "too_large",
        type="positive",
        domain=[s, p],
        description="courses that have a room with not more than this many seats",
    )

    # Equations
    all_lectures = gp.Equation(m, "all_lectures", domain=c, description="all lectures")
    all_lectures[c] = gp.Sum(can[c, p], x[c, p]) == lectures[c]
    one_teacher = gp.Equation(
        m, "one_teacher", domain=[k, p], description="one lecture for the teacher"
    )
    one_teacher[k, p] = gp.Sum(c.where[teach[k, c] & can[c, p]], x[c, p]) <= 1
    no_clash = gp.Equation(
        m, "no_clash", domain=[q, p], description="one lecture for the students"
    )
    no_clash[q, p] = gp.Sum(c.where[of[q, c] & can[c, p]], x[c, p]) <= 1
    enough_rooms = gp.Equation(
        m, "enough_rooms", domain=p, description="a room for each lecture"
    )
    enough_rooms[p] = gp.Sum(can[c, p], x[c, p]) <= len(data.rooms)
    enough_seats = gp.Equation(
        m, "enough_seats", domain=[s, p], description="rooms with enough seats"
    )
    enough_seats[s, p] = (
        gp.Sum(c.where[large[s, c] & can[c, p]], x[c, p]) <= rooms[s] + too_large[s, p]
    )
    used_day = gp.Equation(
        m, "used_day", domain=[c, d], description="days need a lecture"
    )
    used_day[c, d].where[fewest_days[c] > 1] = use[c, d] <= gp.Sum(
        p.where[of_day[d, p] & can[c, p]], x[c, p]
    )
    enough_days = gp.Equation(m, "enough_days", domain=c, description="wanted days")
    enough_days[c].where[fewest_days[c] > 1] = (
        gp.Sum(d, use[c, d]) + missing_days[c] >= fewest_days[c]
    )
    neighbors = gp.Equation(
        m, "neighbors", domain=[q, p], description="lectures next to each other"
    )
    neighbors[q, p] = alone[q, p] >= gp.Sum(c.where[of[q, c] & can[c, p]], x[c, p]) - (
        gp.Sum(gp.Domain(c, r).where[of[q, c] & can[c, r] & next_to[p, r]], x[c, r])
    )

    return gp.Model(
        m,
        "curriculum_timetabling",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum([s, p], step[s] * too_large[s, p])
        + 5 * gp.Sum(c.where[fewest_days[c] > 1], missing_days[c])
        + 2 * gp.Sum([q, p], alone[q, p]),
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The best value is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def main(name: str = "comp01") -> None:
    data = load(name)
    model = build_model(data)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Penalty: {model.objective_value:.0f}")
    print(f"Lower bound: {model.objective_estimation:.1f}")
    x = model.container["x"].records
    print("Courses in each period:")
    for period, chosen in x[x["level"] > 0.5].groupby("p", observed=True):
        print(f"  {period}: {', '.join(chosen['c'])}")


if __name__ == "__main__":
    main(*sys.argv[1:])
