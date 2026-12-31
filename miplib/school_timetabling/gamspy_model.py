"""Make the timetable of a high school that suits its teachers."""

import sys

import gamspy as gp

from miplib.school_timetabling.data_loader import (
    DAY_WEIGHT,
    IDLE_WEIGHT,
    Data,
    load,
)


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    courses = data.courses.rename_axis("course").reset_index()

    # Sets
    c = gp.Set(m, "c", records=courses["course"], description="courses")
    d = gp.Set(m, "d", records=data.days, description="days")
    p = gp.Set(m, "p", records=range(1, data.periods + 1), description="periods")
    b, e = gp.Alias(m, "b", p), gp.Alias(m, "e", p)
    r = gp.Set(
        m,
        "r",
        records=[*courses["teacher"].unique(), *courses["class"].unique()],
        description="teachers and classes",
    )
    k = gp.Set(
        m, "k", domain=r, records=courses["teacher"].unique(), description="teachers"
    )
    joins = gp.Set(
        m,
        "joins",
        domain=[r, c],
        records=[
            *courses[["teacher", "course"]].to_numpy().tolist(),
            *courses[["class", "course"]].to_numpy().tolist(),
        ],
        description="teacher and class of the course",
    )
    never = gp.Set(
        m,
        "never",
        domain=[r, d, p],
        records=data.unavailable,
        description="times without lessons",
    )

    # Parameters
    periods = gp.Parameter(
        m,
        "periods",
        domain=c,
        records=courses[["course", "periods"]],
        description="periods in a week",
    )
    doubles = gp.Parameter(
        m,
        "doubles",
        domain=c,
        records=courses[["course", "doubles"]],
        description="wanted double lessons",
    )
    most_days = gp.Parameter(
        m,
        "most_days",
        domain=r,
        records=list(data.most_days.items()),
        description="wanted limit for the days of the teacher",
    )

    # Variables
    single = gp.Variable(
        m,
        "single",
        type="binary",
        domain=[c, d, p],
        description="1 for a lesson with one period",
    )
    double = gp.Variable(
        m,
        "double",
        type="binary",
        domain=[c, d, p],
        description="1 for a lesson in this period and the next one",
    )
    double.up[c, d, p].where[p.last] = 0
    stay = gp.Variable(
        m,
        "stay",
        type="binary",
        domain=[r, d, b, e],
        description="1 if the teacher is in the school from period b to period e",
    )
    missing = gp.Variable(
        m,
        "missing",
        type="positive",
        domain=c,
        description="missing double lessons",
    )
    extra_days = gp.Variable(
        m,
        "extra_days",
        type="positive",
        domain=r,
        description="days above the limit",
    )

    # Equations
    all_periods = gp.Equation(
        m, "all_periods", domain=c, description="all periods of the course"
    )
    all_periods[c] = gp.Sum([d, p], single[c, d, p] + 2 * double[c, d, p]) == periods[c]
    one_lesson = gp.Equation(
        m, "one_lesson", domain=[c, d], description="one lesson of the course on a day"
    )
    one_lesson[c, d] = gp.Sum(p, single[c, d, p] + double[c, d, p]) <= 1
    no_clash = gp.Equation(
        m, "no_clash", domain=[r, d, p], description="one lesson at the same time"
    )
    no_clash[r, d, p] = gp.Sum(
        joins[r, c], single[c, d, p] + double[c, d, p] + double[c, d, p.lag(1)]
    ) <= gp.Number(1).where[~k[r] & ~never[r, d, p]] + gp.Sum(
        gp.Domain(b, e).where[
            k[r] & ~never[r, d, p] & (b.ord <= p.ord) & (e.ord >= p.ord)
        ],
        stay[r, d, b, e],
    )
    one_stay = gp.Equation(
        m, "one_stay", domain=[r, d], description="the teacher comes once a day"
    )
    one_stay[k[r], d] = (
        gp.Sum(gp.Domain(b, e).where[b.ord <= e.ord], stay[r, d, b, e]) <= 1
    )
    enough_doubles = gp.Equation(
        m, "enough_doubles", domain=c, description="wanted double lessons"
    )
    enough_doubles[c] = gp.Sum([d, p], double[c, d, p]) + missing[c] >= doubles[c]
    few_days = gp.Equation(m, "few_days", domain=r, description="wanted limit for days")
    few_days[r].where[k[r] & most_days[r]] = (
        gp.Sum(gp.Domain(d, b, e).where[b.ord <= e.ord], stay[r, d, b, e])
        <= most_days[r] + extra_days[r]
    )

    # A teacher has idle periods if the time in the school is longer than the lessons.
    idle = gp.Sum(
        gp.Domain(r, d, b, e).where[k[r] & (b.ord <= e.ord)],
        (e.ord - b.ord + 1) * stay[r, d, b, e],
    ) - gp.Sum(c, periods[c])
    return gp.Model(
        m,
        "school_timetabling",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(c, missing[c])
        + IDLE_WEIGHT * idle
        + DAY_WEIGHT * gp.Sum(k[r], extra_days[r]),
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The best value is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    # The bound is good, but good timetables are hard to find. Search more often.
    search = {"heurfreq": 5, "rinsheur": 20}
    model.solve(solver="CPLEX", options=options, solver_options=search)


def main(name: str = "BrazilInstance1") -> None:
    data = load(name)
    model = build_model(data)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Penalty: {model.objective_value:.0f}")
    print(f"Lower bound: {model.objective_estimation:.1f}")
    lessons = get_lessons(model)
    print("Teachers of each class:")
    for name, group in data.courses.groupby("class"):
        teachers = {
            time: teacher
            for course, teacher in group["teacher"].items()
            for time in lessons.get(course, [])
        }
        for day in data.days:
            row = [teachers.get((day, t), "-") for t in range(1, data.periods + 1)]
            print(f"  {name} {day}: {' '.join(f'{teacher:>3}' for teacher in row)}")


def get_lessons(model: gp.Model) -> dict[str, list[tuple[str, int]]]:
    """Return the days and periods of each course."""
    lessons = {}
    for name, length in [("single", 1), ("double", 2)]:
        records = model.container[name].records
        chosen = records[records["level"] > 0.5].iloc[:, :3].to_numpy()
        for course, day, period in chosen:
            times = [(day, int(period) + extra) for extra in range(length)]
            lessons.setdefault(course, []).extend(times)
    return lessons


if __name__ == "__main__":
    main(*sys.argv[1:])
