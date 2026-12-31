from collections import Counter, defaultdict
from dataclasses import replace

import gamspy as gp
import pytest

from common.reference import Proven, Published
from miplib.college_timetable.data_loader import Data, load
from miplib.college_timetable.gamspy_model import DAYS, build_model, solve

# Pairs of periods without a break between
NEIGHBORS = {(1, 2), (2, 3), (3, 4), (5, 6), (6, 7)}


def get_solution(data: Data, model: gp.Model) -> tuple[dict, dict]:
    """Return the times of all sections, and the sections of all groups."""
    m = model.container
    times, sections = defaultdict(set), defaultdict(set)
    start = m["start"].records
    for section, day, period in start[start["level"] > 0.5].iloc[:, :3].to_numpy():
        section = int(section)
        length = data.labs[section][1] if section in data.labs else 1
        times[section] |= {(day, int(period) + extra) for extra in range(length)}
    assign = m["assign"].records
    for group, section in assign[assign["level"] > 0.5].iloc[:, :2].to_numpy():
        sections[group].add(int(section))
    return times, sections


def check_timetable(data: Data, times: dict, sections: dict):
    """Check all rules that a timetable must follow."""
    everything = data.lectures | data.labs
    # All sections have all their periods, and the given times are used.
    assert {s: len(times[s]) for s in everything} == {
        s: section[1] for s, section in everything.items()
    }
    assert all(set(given) <= times[s] for s, given in data.fixed.items())
    # Lectures are on different days. A lab is on one day, without a break.
    for s in data.lectures:
        assert len({day for day, _ in times[s]}) == len(times[s])
    for s, lab in data.labs.items():
        assert len({day for day, _ in times[s]}) == 1
        periods = sorted(period for _, period in times[s])
        assert periods == list(range(periods[0], periods[0] + lab[1]))
        assert periods[-1] <= 7
        if lab[1] < 4:
            assert not {4, 5} <= set(periods)
        else:
            assert periods == [1, 2, 3, 4]
    # Rooms and professors
    used = Counter((everything[s][4], *time) for s in times for time in times[s])
    assert all(number <= data.rooms[room[0]] for room, number in used.items())
    teaching = Counter((everything[s][2], *time) for s in times for time in times[s])
    assert max(teaching.values()) == 1
    # Groups
    students = Counter()
    for group, (size, courses) in data.groups.items():
        mine = sections[group]
        assert sorted(everything[s][0] for s in mine) == sorted(courses)
        busy = [time for s in mine for time in times[s]]
        assert len(busy) == len(set(busy))
        students.update(dict.fromkeys(mine, size))
        for lab in mine & set(data.labs):
            tie = data.labs[lab][5]
            tied = {s for s, lecture in data.lectures.items() if lecture[5] == tie > 0}
            if not any(everything[s][0] in courses for s in tied):
                continue
            (lecture,) = tied & mine
            for day, period in times[lecture]:
                for other_day, other in times[lab]:
                    pair = tuple(sorted((period, other)))
                    assert day != other_day or pair not in NEIGHBORS
    assert all(number <= everything[s][3] for s, number in students.items())


def compute_penalty(data: Data, times: dict) -> int:
    everything = data.lectures | data.labs
    teaching = defaultdict(set)
    for s, section in everything.items():
        teaching[section[2]] |= times[s]
    total = 0
    for professor, busy in teaching.items():
        days = {day for day, _ in busy}
        off = data.days_off.get(professor)
        weight = 1005 if professor in data.second_job else 5
        total += weight * sum(day == off for day, _ in busy)
        total += sum({(day, 1), (day, 7)} <= busy for day in days)
        total += 200 * (len(days) == 5)
        if professor not in data.second_job and len(busy) > 8:
            total += "T" not in days
    for s, lecture in data.lectures.items():
        if lecture[1] == 3:
            days = sorted(DAYS.index(day) for day, _ in times[s])
            total += days[2] - days[0] == 2
    return total


def check(data: Data, reference: Proven | Published):
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1 + 1e-6
    assert reference.matches(model.objective_value)
    times, sections = get_solution(data, model)
    check_timetable(data, times, sections)
    assert compute_penalty(data, times) == round(model.objective_value)


@pytest.mark.full_license
@pytest.mark.parametrize("number", ["2", "4"])
def test_first_groups(number: str):
    check(load(number), Proven(0, "no wish is broken", integer=True))


# One professor for each kind of wish, and one room
SMALL = Data(
    lectures={1: ("A", 3, 1, 10, 1, 0), 2: ("B", 3, 2, 10, 1, 7)},
    labs={3: ("B lab", 2, 2, 10, 1, 7), 4: ("C lab", 4, 3, 10, 1, 0)},
    fixed={1: [("M", 1)]},
    rooms={1: 1},
    groups={"g": (10, ["A", "B", "B lab", "C lab"])},
    days_off={1: "F"},
    second_job=[3],
)


@pytest.mark.parametrize(
    ("changes", "penalty"),
    [
        ({}, 0),
        # The lecture must be on the day off.
        ({"fixed": {1: [("F", 1)]}}, 5),
        ({"fixed": {1: [("F", 1)]}, "second_job": [1, 3]}, 1005),
        # The lecture is on three days in a row.
        ({"fixed": {1: [("M", 1), ("T", 1), ("W", 1)]}}, 1),
        # Professor 2 teaches on four other days, in the first and the last period.
        ({"fixed": {2: [("M", 1), ("T", 2), ("R", 2)], 3: [("M", 6)]}}, 1),
        # The lab ends before the last period.
        ({"fixed": {2: [("M", 1), ("T", 2), ("R", 2)], 3: [("M", 5)]}}, 0),
        # Professor 2 works on all days.
        (
            {
                "lectures": {
                    1: ("A", 3, 1, 10, 1, 0),
                    2: ("B", 4, 2, 10, 1, 7),
                },
                "fixed": {2: [("M", 5), ("T", 5), ("W", 5), ("R", 5)], 3: [("F", 5)]},
            },
            200,
        ),
    ],
)
def test_wishes(changes: dict, penalty: int):
    check(replace(SMALL, **changes), Proven(penalty, "by hand", integer=True))


@pytest.mark.parametrize(("second_job", "penalty"), [([], 1), ([1], 0)])
def test_tuesday(second_job: list[int], penalty: int):
    # Three lectures with 3 periods, and none can be on Tuesday.
    times = [[("M", p), ("W", p), ("R", p)] for p in (2, 3, 4)]
    lectures = {s: (f"A{s}", 3, 1, 10, 1, 0) for s in (1, 2, 3)}
    fixed = dict(zip(lectures, times, strict=True))
    data = replace(SMALL, lectures=lectures, labs={}, fixed=fixed)
    groups = {"g": (10, ["A1", "A2", "A3"])}
    data = replace(data, groups=groups, days_off={}, second_job=second_job)
    check(data, Proven(penalty, "by hand", integer=True))


@pytest.mark.parametrize(
    "changes",
    [
        # Not enough seats
        {"groups": {"g": (11, ["A"])}},
        # The lab is directly after its lecture, or before it.
        {"fixed": {2: [("M", 1)], 3: [("M", 2)]}},
        {"fixed": {2: [("M", 7)], 3: [("M", 5)]}},
        # The same time for two sections with one room
        {"fixed": {1: [("M", 1)], 2: [("M", 1)]}},
        # Two rooms, but the same group
        {"fixed": {1: [("M", 1)], 2: [("M", 1)]}, "rooms": {1: 2}},
    ],
)
def test_not_possible(changes: dict):
    model = build_model(replace(SMALL, **changes))
    solve(model)
    assert model.status in (
        gp.ModelStatus.InfeasibleGlobal,
        gp.ModelStatus.IntegerInfeasible,
        gp.ModelStatus.InfeasibleNoSolution,
    )


def test_break_is_enough():
    # Period 4 and period 5 have the lunch break between.
    data = replace(SMALL, fixed={2: [("M", 4)], 3: [("M", 5)]})
    check(data, Proven(0, "by hand", integer=True))


def test_first_periods():
    # A lab can't go over the lunch break. With 4 periods, it is in the morning.
    labs = {s: (f"L{s}", s, 1, 10, 1, 0) for s in (2, 3, 4)}
    lectures = {1: ("A", 1, 1, 10, 1, 0)}
    groups = {"g": (10, ["A"])}
    data = replace(SMALL, lectures=lectures, labs=labs, fixed={}, groups=groups)
    data = replace(data, second_job=[])
    can = build_model(data).container["can"].records.iloc[:, :2].astype(int)
    periods = can.groupby(can.columns[0])[can.columns[1]].apply(set).to_dict()
    assert periods == {1: {*range(1, 8)}, 2: {1, 2, 3, 5, 6}, 3: {1, 2, 5}, 4: {1}}


def test_data():
    # Sums of the numbers in the original model
    data = load("10")
    everything = data.lectures | data.labs
    assert len(everything) == 49
    periods = {course: number for course, number, *_ in everything.values()}
    assert [
        sum(periods[c] for c in courses) for _, courses in data.groups.values()
    ] == [*(29, 29, 27, 27, 30, 30, 30, 26, 34, 25)]
    assert [size for size, _ in data.groups.values()] == [
        7,
        15,
        6,
        15,
        2,
        2,
        15,
        15,
        1,
        2,
    ]
    assert sum(data.rooms.values()) == 29
    assert Counter(data.days_off.values()) == {"M": 6, "F": 5}
    assert [p for p, day in data.days_off.items() if day == "F"] == [2, 4, 6, 9, 12]
    # The lectures for the labs with a tie, in the order of the labs
    lecture = {tie: s for s, (*_, tie) in data.lectures.items() if tie}
    ties = [tie for *_, tie in data.labs.values() if tie]
    assert [lecture[t] for t in ties] == [12, 14, 16, 18, 20, 22, 22, 35, 36, 37, 38]
