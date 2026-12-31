from collections import defaultdict
from dataclasses import replace
from itertools import combinations, product

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Proven, Published
from miplib.curriculum_timetabling.data_loader import Data, load
from miplib.curriculum_timetabling.gamspy_model import build_model, solve

Times = dict[str, set[tuple[int, int]]]  # days and periods of each course


def is_possible(data: Data, times: Times) -> bool:
    together = [
        *data.curricula.values(),
        *(list(group.index) for _, group in data.courses.groupby("teacher")),
    ]
    taught = [time for chosen in times.values() for time in chosen]
    return (
        all(len(times[c]) == n for c, n in data.courses["lectures"].items())
        and all((day, period) not in times[c] for c, day, period in data.unavailable)
        and all(taught.count(time) <= len(data.rooms) for time in taught)
        and all(
            times[one].isdisjoint(times[two])
            for group in together
            for one, two in combinations(group, 2)
        )
    )


def compute_penalty(data: Data, times: Times) -> int:
    total = 0
    # The largest course gets the largest room, and so on.
    sizes = defaultdict(list)
    for course, chosen in times.items():
        for time in chosen:
            sizes[time].append(data.courses["students"][course])
    for students in sizes.values():
        rooms = sorted(data.rooms, reverse=True)
        pairs = zip(sorted(students, reverse=True), rooms, strict=False)
        total += sum(max(0, size - seats) for size, seats in pairs)
    for course, chosen in times.items():
        days = len({day for day, _ in chosen})
        total += 5 * max(0, data.courses["days"][course] - days)
    for group in data.curricula.values():
        busy = {time for course in group for time in times[course]}
        total += 2 * sum(
            (day, period - 1) not in busy and (day, period + 1) not in busy
            for day, period in busy
        )
    return total


def check(data: Data, reference: Proven | Published):
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1 + 1e-6
    assert reference.matches(model.objective_value)

    times = {course: set() for course in data.courses.index}
    x = model.container["x"].records
    for course, slot in x[x["level"] > 0.5].iloc[:, :2].to_numpy():
        day, period = slot[1:].split("p")
        times[course].add((int(day), int(period)))
    assert is_possible(data, times)
    assert compute_penalty(data, times) == round(model.objective_value)


def make_data(courses: list[tuple], days: int, periods: int, **changes) -> Data:
    columns = ["course", "teacher", "lectures", "days", "students"]
    frame = pd.DataFrame(courses, columns=columns).set_index("course")
    data = Data(days, periods, frame, [20, 10], {}, [])
    return replace(data, **changes)


SMALL = [("a", "t1", 2, 2, 25), ("b", "t2", 2, 1, 15), ("c", "t1", 1, 1, 12)]


@pytest.mark.parametrize(
    "data",
    [
        make_data(SMALL, 2, 3, curricula={"q": ["a", "b"], "r": ["c"]}),
        make_data(SMALL, 2, 3, curricula={"q": ["b", "c"]}, rooms=[20, 13, 5]),
        # Course a can only be on one day.
        make_data(
            SMALL,
            2,
            3,
            curricula={"q": ["a", "c"], "r": ["b", "c"]},
            unavailable=[("a", 1, period) for period in range(3)] + [("b", 0, 1)],
        ),
        # Only one room, so all lectures are in different periods.
        make_data(SMALL, 2, 3, curricula={"q": ["a", "b"]}, rooms=[14]),
        # Two rooms with the same size, and wanted days that are not possible
        make_data(
            [("a", "t1", 2, 3, 30), ("b", "t2", 2, 2, 30), ("c", "t3", 1, 1, 9)],
            2,
            3,
            curricula={"q": ["a", "b", "c"]},
            rooms=[8, 8],
        ),
    ],
)
def test_all_timetables(data: Data):
    slots = list(product(range(data.days), range(data.periods)))
    choices = [combinations(slots, count) for count in data.courses["lectures"]]
    tables = (
        dict(zip(data.courses.index, map(set, choice), strict=True))
        for choice in product(*choices)
    )
    best = min(
        compute_penalty(data, times) for times in tables if is_possible(data, times)
    )
    check(data, Proven(best, "all timetables", integer=True))


@pytest.mark.download
@pytest.mark.full_license
@pytest.mark.parametrize(("name", "penalty"), [("comp01", 4), ("comp11", 0)])
def test_instances(name: str, penalty: int):
    check(load(name), Proven(penalty, "CPLEX", integer=True))


@pytest.mark.download
@pytest.mark.full_license
def test_comp08():
    check(load("comp08"), Published(37, "MIPLIB 2017", integer=True))


@pytest.mark.download
def test_data():
    data = load("comp01")
    assert (data.days, data.periods) == (5, 6)
    assert len(data.courses) == 30
    assert data.courses.loc["c0001"].tolist() == ["t000", 6, 4, 130]
    assert data.courses["lectures"].sum() == 160
    assert data.rooms == [200, 100, 9, 30, 20, 30]
    assert len(data.curricula) == 14
    assert len(data.unavailable) == 53
    assert data.unavailable[0] == ("c0001", 4, 0)
