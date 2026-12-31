"""Timetabling: schedule all lessons without giving anyone two at the same time."""

import sys

import gamspy as gp

from or_library.timetabling.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    numbers = range(1, data.size + 1)

    # Sets
    c = gp.Set(m, "c", records=numbers, description="classes")
    t = gp.Set(m, "t", records=numbers, description="teachers")
    r = gp.Set(m, "r", records=numbers, description="rooms")
    p = gp.Set(m, "p", records=range(1, data.periods + 1), description="periods")

    # Parameters
    lessons = gp.Parameter(
        m,
        "lessons",
        domain=[c, t, r],
        records=data.lessons,
        description="lessons that class c needs with teacher t in room r",
    )

    # Variables
    meet = gp.Variable(
        m,
        "meet",
        type="binary",
        domain=[c, t, r, p],
        description="1 if class c meets teacher t in room r in period p",
    )

    # Equations
    teach_all = gp.Equation(
        m, "teach_all", domain=[c, t, r], description="all lessons take place"
    )
    teach_all[c, t, r] = gp.Sum(p, meet[c, t, r, p]) == lessons[c, t, r]

    one_per_class = gp.Equation(
        m,
        "one_per_class",
        domain=[c, p],
        description="a class has at most one lesson per period",
    )
    one_per_class[c, p] = gp.Sum([t, r], meet[c, t, r, p]) <= 1

    one_per_teacher = gp.Equation(
        m,
        "one_per_teacher",
        domain=[t, p],
        description="a teacher has at most one lesson per period",
    )
    one_per_teacher[t, p] = gp.Sum([c, r], meet[c, t, r, p]) <= 1

    one_per_room = gp.Equation(
        m,
        "one_per_room",
        domain=[r, p],
        description="a room has at most one lesson per period",
    )
    one_per_room[r, p] = gp.Sum([c, t], meet[c, t, r, p]) <= 1

    # Any timetable without clashes is as good as any other, so there is no objective.
    return gp.Model(
        m,
        "timetabling",
        equations=[teach_all, one_per_class, one_per_teacher, one_per_room],
        problem="MIP",
        sense="feasibility",
    )


def get_timetable(model: gp.Model) -> list[tuple[int, int, int, int]]:
    """Return the period, class, teacher and room of each lesson."""
    meet = model.container["meet"].records
    chosen = meet[meet["level"] > 0.5][["p", "c", "t", "r"]].astype(int)
    return sorted(chosen.itertuples(index=False, name=None))


def main(name: str = "hdtt4") -> None:
    model = build_model(load(name))
    model.solve()

    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No timetable found for {name}: {model.status.name}")

    print(f"{name}: all lessons are scheduled without clashes")
    for period, class_, teacher, room in get_timetable(model):
        print(f"Period {period}: class {class_} meets teacher {teacher} in room {room}")


if __name__ == "__main__":
    main(*sys.argv[1:])
