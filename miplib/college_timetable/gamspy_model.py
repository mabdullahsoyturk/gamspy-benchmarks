"""Make the timetable of a small college."""

import sys

import gamspy as gp
import pandas as pd

from miplib.college_timetable.data_loader import Data, load

DAYS = ["M", "T", "W", "R", "F"]
PERIODS = range(1, 8)
# Periods in which a lab with this number of periods can start. It has no break, and the
# lunch break is after period 4. Labs with 4 periods are always in the morning.
LAB_STARTS = {2: [1, 2, 3, 5, 6], 3: [1, 2, 5], 4: [1]}
# Professors with more periods than this should teach on Tuesday.
MANY_PERIODS = 8


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    columns = ["course", "periods", "professor", "seats", "type", "tie"]
    lectures = pd.DataFrame.from_dict(data.lectures, "index", columns=columns)
    labs = pd.DataFrame.from_dict(data.labs, "index", columns=columns)
    sections = pd.concat([lectures, labs]).rename_axis("section").reset_index()
    needs = [
        (group, course)
        for group, (_, needed) in data.groups.items()
        for course in needed
    ]
    work = sections.groupby("professor")["periods"].sum()

    # Sets
    s = gp.Set(m, "s", records=sections["section"], description="sections of courses")
    u = gp.Alias(m, "u", s)
    lecture = gp.Set(
        m, "lecture", domain=s, records=lectures.index, description="lectures"
    )
    d = gp.Set(m, "d", records=DAYS, description="days")
    t = gp.Set(m, "t", records=PERIODS, description="periods")
    n, v = gp.Alias(m, "n", t), gp.Alias(m, "v", t)
    can = gp.Set(
        m,
        "can",
        domain=[s, t],
        records=[(section, start) for section in lectures.index for start in PERIODS]
        + [
            (section, start)
            for section, periods in labs["periods"].items()
            for start in LAB_STARTS[periods]
        ],
        description="possible first periods",
    )
    cover = gp.Set(
        m,
        "cover",
        domain=[s, t, n],
        records=[
            (section, start, start) for section in lectures.index for start in PERIODS
        ]
        + [
            (section, start, start + extra)
            for section, periods in labs["periods"].items()
            for start in LAB_STARTS[periods]
            for extra in range(periods)
        ],
        description="period n is in the class that starts in period t",
    )
    neighbor = gp.Set(
        m,
        "neighbor",
        domain=[t, n],
        records=[(1, 2), (2, 3), (3, 4), (5, 6), (6, 7)],
        description="periods without a break between",
    )
    fixed = gp.Set(
        m,
        "fixed",
        domain=[s, d, t],
        records=[
            (section, *time) for section, times in data.fixed.items() for time in times
        ],
        description="given times",
    )
    p = gp.Set(m, "p", records=work.index, description="professors")
    teach = gp.Set(
        m,
        "teach",
        domain=[p, s],
        records=sections[["professor", "section"]],
        description="the professor teaches the section",
    )
    day_off = gp.Set(
        m,
        "day_off",
        domain=[p, d],
        records=list(data.days_off.items()),
        description="the professor wants to be free",
    )
    second_job = gp.Set(
        m,
        "second_job",
        domain=p,
        records=data.second_job,
        description="professors with a second job",
    )
    busy = gp.Set(
        m,
        "busy",
        domain=p,
        records=work.index[(work > MANY_PERIODS) & ~work.index.isin(data.second_job)],
        description="professors that should teach on Tuesday",
    )
    y = gp.Set(m, "y", records=sections["type"].unique(), description="types of rooms")
    has_type = gp.Set(
        m,
        "has_type",
        domain=[s, y],
        records=sections[["section", "type"]],
        description="type of room for the section",
    )
    c = gp.Set(m, "c", records=sections["course"].unique(), description="courses")
    of = gp.Set(
        m,
        "of",
        domain=[c, s],
        records=sections[["course", "section"]],
        description="sections of the course",
    )
    g = gp.Set(m, "g", records=list(data.groups), description="groups of students")
    need = gp.Set(
        m, "need", domain=[g, c], records=needs, description="courses of the group"
    )
    join = gp.Set(
        m, "join", domain=[g, s], description="sections that the group can join"
    )
    join[g, s] = gp.Sum(need[g, c].where[of[c, s]], 1)
    tied = gp.Set(
        m,
        "tied",
        domain=[s, u],
        records=[
            (one, two)
            for one, tie in lectures["tie"].items()
            for two in labs.index[labs["tie"] == tie]
            if tie > 0
        ],
        description="lecture and lab that belong together",
    )

    # Parameters
    classes = gp.Parameter(
        m,
        "classes",
        domain=s,
        records=[
            *lectures["periods"].items(),
            *((section, 1) for section in labs.index),
        ],
        description="classes in a week, where a lab is one long class",
    )
    seats = gp.Parameter(
        m,
        "seats",
        domain=s,
        records=sections[["section", "seats"]],
        description="seats",
    )
    size = gp.Parameter(
        m,
        "size",
        domain=g,
        records=[(group, students) for group, (students, _) in data.groups.items()],
        description="students in the group",
    )
    rooms = gp.Parameter(
        m, "rooms", domain=y, records=list(data.rooms.items()), description="rooms"
    )

    # Variables
    start = gp.Variable(
        m,
        "start",
        type="binary",
        domain=[s, d, t],
        description="1 if a class of the section starts then",
    )
    start.lo[fixed] = 1
    assign = gp.Variable(
        m,
        "assign",
        type="binary",
        domain=[g, s],
        description="1 if the group is in the section",
    )
    attend = gp.Variable(
        m,
        "attend",
        type="binary",
        domain=[g, s, d, t],
        description="1 if the group has a class of the section that starts then",
    )
    works = gp.Variable(
        m,
        "works",
        type="binary",
        domain=[p, d],
        description="1 if the professor works on this day",
    )
    not_free = gp.Variable(
        m,
        "not_free",
        type="positive",
        domain=[p, d, t],
        description="1 for a class on the day off",
    )
    long_day = gp.Variable(
        m,
        "long_day",
        type="positive",
        domain=[p, d],
        description="1 if the professor teaches in the first and in the last period",
    )
    no_break = gp.Variable(
        m,
        "no_break",
        type="positive",
        domain=p,
        description="1 if the professor works on all days",
    )
    no_tuesday = gp.Variable(
        m,
        "no_tuesday",
        type="positive",
        domain=p,
        description="1 if the professor doesn't work on Tuesday",
    )
    in_row = gp.Variable(
        m,
        "in_row",
        type="positive",
        domain=[s, d],
        description="1 for lectures on three days in a row",
    )

    # Equations
    all_classes = gp.Equation(m, "all_classes", domain=s, description="all classes")
    all_classes[s] = gp.Sum([d, can[s, t]], start[s, d, t]) == classes[s]
    one_a_day = gp.Equation(
        m, "one_a_day", domain=[s, d], description="one lecture on a day"
    )
    one_a_day[lecture[s], d] = gp.Sum(can[s, t], start[s, d, t]) <= 1
    enough_rooms = gp.Equation(
        m, "enough_rooms", domain=[y, d, n], description="rooms of each type"
    )
    enough_rooms[y, d, n] = (
        gp.Sum(gp.Domain(s, t).where[has_type[s, y] & cover[s, t, n]], start[s, d, t])
        <= rooms[y]
    )
    one_class = gp.Equation(
        m, "one_class", domain=[p, d, n], description="one class for the professor"
    )
    one_class[p, d, n] = (
        gp.Sum(gp.Domain(s, t).where[teach[p, s] & cover[s, t, n]], start[s, d, t])
        <= works[p, d]
    )
    one_section = gp.Equation(
        m, "one_section", domain=[g, c], description="one section of each course"
    )
    one_section[need[g, c]] = gp.Sum(of[c, s], assign[g, s]) == 1
    enough_seats = gp.Equation(m, "enough_seats", domain=s, description="seats")
    enough_seats[s] = gp.Sum(join[g, s], size[g] * assign[g, s]) <= seats[s]
    with_lecture = gp.Equation(
        m, "with_lecture", domain=[g, s, u], description="a lab has its own lecture"
    )
    with_lecture[g, s, u].where[tied[s, u] & join[g, s] & join[g, u]] = (
        assign[g, u] <= assign[g, s]
    )
    attend_all = gp.Equation(
        m, "attend_all", domain=[g, s], description="the group attends all classes"
    )
    attend_all[join[g, s]] = (
        gp.Sum([d, can[s, t]], attend[g, s, d, t]) == classes[s] * assign[g, s]
    )
    only_classes = gp.Equation(
        m, "only_classes", domain=[g, s, d, t], description="only if there is a class"
    )
    only_classes[g, s, d, t].where[join[g, s] & can[s, t]] = (
        attend[g, s, d, t] <= start[s, d, t]
    )
    no_clash = gp.Equation(
        m, "no_clash", domain=[g, d, n], description="one class for the group"
    )
    no_clash[g, d, n] = (
        gp.Sum(gp.Domain(s, t).where[join[g, s] & cover[s, t, n]], attend[g, s, d, t])
        <= 1
    )
    break_between = gp.Equation(
        m,
        "break_between",
        domain=[g, s, u, d, t, n],
        description="no lecture directly before or after its lab",
    )
    break_between[g, s, u, d, t, n].where[
        tied[s, u] & join[g, s] & join[g, u] & (neighbor[t, n] | neighbor[n, t])
    ] = attend[g, s, d, t] + gp.Sum(cover[u, v, n], attend[g, u, d, v]) <= 1
    on_day_off = gp.Equation(
        m, "on_day_off", domain=[p, d, n], description="class on the day off"
    )
    on_day_off[day_off[p, d], n] = (
        gp.Sum(gp.Domain(s, t).where[teach[p, s] & cover[s, t, n]], start[s, d, t])
        <= not_free[p, d, n]
    )
    first_and_last = gp.Equation(
        m, "first_and_last", domain=[p, d], description="first and last period"
    )
    first_and_last[p, d] = (
        gp.Sum(
            gp.Domain(s, t, n).where[
                teach[p, s] & cover[s, t, n] & ((n.val == 1) | (n.val == 7))
            ],
            start[s, d, t],
        )
        <= 1 + long_day[p, d]
    )
    four_days = gp.Equation(m, "four_days", domain=p, description="one day at home")
    four_days[p] = gp.Sum(d, works[p, d]) <= 4 + no_break[p]
    tuesday = gp.Equation(m, "tuesday", domain=p, description="work on Tuesday")
    tuesday[busy[p]] = (
        gp.Sum(gp.Domain(s, t).where[teach[p, s] & can[s, t]], start[s, "T", t])
        + no_tuesday[p]
        >= 1
    )
    three_days = gp.Equation(
        m, "three_days", domain=[s, d], description="lectures on three days in a row"
    )
    three_days[lecture[s], d].where[(classes[s] == 3) & (d.ord <= 3)] = (
        gp.Sum(
            can[s, t],
            start[s, d, t] + start[s, d.lead(1), t] + start[s, d.lead(2), t],
        )
        <= 2 + in_row[s, d]
    )

    return gp.Model(
        m,
        "college_timetable",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(
            gp.Domain(p, d, n).where[day_off[p, d]],
            (5 + gp.Number(1000).where[second_job[p]]) * not_free[p, d, n],
        )
        + gp.Sum([p, d], long_day[p, d])
        + 200 * gp.Sum(p, no_break[p])
        + gp.Sum(busy[p], no_tuesday[p])
        + gp.Sum([lecture[s], d], in_row[s, d]),
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The best value is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def main(number: str = "4") -> None:
    data = load(number)
    model = build_model(data)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Penalty: {model.objective_value:.0f}")
    print(f"Lower bound: {model.objective_estimation:.1f}")
    start, assign = (model.container[name].records for name in ("start", "assign"))
    chosen = start[start["level"] > 0.5]
    members = assign[assign["level"] > 0.5]
    for section, times in chosen.groupby("s", observed=True):
        course = (data.lectures | data.labs)[int(section)][0]
        when = ", ".join(times["d"].astype(str) + times["t"].astype(str))
        groups = ", ".join(members.loc[members["s"] == section, "g"])
        print(f"  {section} {course}: {when} (groups: {groups or 'none'})")


if __name__ == "__main__":
    main(*sys.argv[1:])
