import xml.etree.ElementTree as ET
from collections import defaultdict
from itertools import product
from pathlib import Path

import gamspy as gp
import pandas as pd
import pytest

from common.instances import locate
from common.reference import Proven, Published
from miplib.school_timetabling import data_loader
from miplib.school_timetabling.data_loader import Data, load
from miplib.school_timetabling.gamspy_model import build_model, get_lessons, solve

Lessons = dict[str, list[tuple[str, int]]]  # days and periods of each course


def is_possible(data: Data, lessons: Lessons) -> bool:
    busy = [
        (name, *time)
        for course, times in lessons.items()
        for name in data.courses.loc[course, ["teacher", "class"]]
        for time in times
    ]
    if len(busy) != len(set(busy)) or not set(busy).isdisjoint(data.unavailable):
        return False
    for course, length in data.courses["periods"].items():
        times = sorted(lessons.get(course, []))
        if len(times) != length:
            return False
        for day in data.days:
            periods = [period for other, period in times if other == day]
            # Only one lesson on a day, with one or two periods
            if len(periods) > 2 or (len(periods) == 2 and periods[1] != periods[0] + 1):
                return False
    return True


def compute_penalty(data: Data, lessons: Lessons) -> int:
    total = 0
    teaching = defaultdict(list)
    for course, (teacher, _, _, doubles) in data.courses.iterrows():
        days = [day for day, _ in lessons[course]]
        total += max(0, doubles - sum(days.count(day) == 2 for day in data.days))
        for day, period in lessons[course]:
            teaching[teacher, day].append(period)
    for periods in teaching.values():
        total += 3 * (max(periods) - min(periods) + 1 - len(periods))
    for teacher, limit in data.most_days.items():
        total += 9 * max(0, sum(name == teacher for name, _ in teaching) - limit)
    return total


def check(data: Data, reference: Proven | Published):
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1 + 1e-6
    assert reference.matches(model.objective_value)
    lessons = get_lessons(model)
    assert is_possible(data, lessons)
    assert compute_penalty(data, lessons) == round(model.objective_value)


def find_best(data: Data) -> int:
    """Return the smallest penalty by trying all timetables."""
    slots = [
        (day, period) for day in data.days for period in range(1, data.periods + 1)
    ]
    names = data.courses.index
    classes = data.courses.groupby("class").groups.values()
    tables = [list(product([*group, None], repeat=len(slots))) for group in classes]
    lengths = data.courses["periods"]
    best = 10**9
    for group, options in zip(classes, tables, strict=True):
        options[:] = [
            table
            for table in options
            if all(table.count(course) == lengths[course] for course in group)
        ]
    for choice in product(*tables):
        lessons = {name: [] for name in names}
        for table in choice:
            for slot, course in zip(slots, table, strict=True):
                if course:
                    lessons[course].append(slot)
        if is_possible(data, lessons):
            best = min(best, compute_penalty(data, lessons))
    return best


def make_data(
    courses: list[tuple], periods: int, most_days: dict, unavailable: list
) -> Data:
    columns = ["course", "teacher", "class", "periods", "doubles"]
    frame = pd.DataFrame(courses, columns=columns).set_index("course")
    return Data(["Mo", "Tu"], periods, frame, most_days, unavailable)


@pytest.mark.parametrize(
    "data",
    [
        make_data(
            [("a", "T1", "S1", 3, 1), ("b", "T2", "S1", 2, 1), ("c", "T1", "S2", 2, 0)],
            3,
            {"T1": 1, "T2": 1},
            [],
        ),
        # Teachers with idle periods, because they are not always there
        make_data(
            [("a", "T1", "S1", 2, 0), ("b", "T2", "S1", 2, 1), ("c", "T1", "S2", 1, 0)],
            4,
            {"T1": 1, "T2": 2},
            [("T1", "Mo", 2), ("T1", "Mo", 3), ("T1", "Tu", 2), ("T1", "Tu", 3)],
        ),
        # The teacher would like to go home in between, but this is not a second stay.
        make_data(
            [("a", "T1", "S1", 2, 0), ("b", "T1", "S2", 2, 0)],
            4,
            {"T1": 3},
            [
                (name, day, t)
                for name in ("T1",)
                for day in ("Mo", "Tu")
                for t in (2, 3)
            ],
        ),
        # The wanted double lessons are not possible.
        make_data(
            [("a", "T1", "S1", 2, 2), ("b", "T2", "S1", 1, 0), ("c", "T2", "S2", 3, 1)],
            3,
            {"T1": 2, "T2": 1},
            [("T1", "Mo", 2), ("S1", "Tu", 1)],
        ),
    ],
)
def test_all_timetables(data: Data):
    check(data, Proven(find_best(data), "all timetables", integer=True))


@pytest.mark.download
def test_instance1():
    check(load(), Published(41, "HSTT project", integer=True))


@pytest.mark.download
@pytest.mark.parametrize(
    ("name", "group", "penalty"),
    [
        ("BrazilInstance1", "LectioIntegerProgramming", 41),
        ("BrazilInstance2", "Lectio", 5),
        ("BrazilInstance3", "LectioIntegerProgramming", 24),
    ],
)
def test_published_solutions(name: str, group: str, penalty: int):
    # The files also have solutions. With our rules, they have the published penalty.
    root = ET.parse(locate(Path(__file__).parent, name)).getroot()
    (solution,) = (
        solution
        for solutions in root.iter("SolutionGroup")
        if group in solutions.get("Id")
        for solution in solutions.iter("Solution")
    )
    data = load(name)
    lessons = {course: [] for course in data.courses.index}
    for event in solution.iter("Event"):
        day, period = event.find("Time").get("Reference").split("_")
        length = int(event.findtext("Duration") or 1)
        times = [(day, int(period) + extra) for extra in range(length)]
        lessons[event.get("Reference")] += times
    assert is_possible(data, lessons)
    assert compute_penalty(data, lessons) == penalty


@pytest.mark.download
def test_data():
    data = load("BrazilInstance3")
    assert data.days == ["Mo", "Tu", "We", "Th", "Fr"]
    assert data.periods == 5
    assert len(data.courses) == 69
    assert data.courses["periods"].sum() == 200
    assert data.courses.loc["T1-S1"].tolist() == ["T1", "S1", 5, 2]
    assert data.courses["doubles"].sum() == 37 + 2 * 19
    assert (data.most_days["T4"], data.most_days["T1"]) == (2, 3)
    assert len(data.unavailable) == 16 * 5


def test_too_few_days(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    # The model has no penalty for this, so the loader must not ignore it.
    rule = """
    <ClusterBusyTimesConstraint Id="days"><Required>false</Required><Weight>9</Weight>
    <CostFunction>Linear</CostFunction><AppliesTo><Resource Reference="T1"/></AppliesTo>
    <Minimum>{}</Minimum><Maximum>3</Maximum></ClusterBusyTimesConstraint>
    """
    file = tmp_path / "small.xml"
    monkeypatch.setattr(data_loader, "locate", lambda folder, name: file)
    text = """<A><Instance><Times><Time Id="Mo_1"/></Times><Events><Event Id="a">
    <Duration>1</Duration><Resources>
    <Resource Reference="T1"><Role>Teacher</Role></Resource>
    <Resource Reference="S1"><Role>Class</Role></Resource>
    </Resources></Event></Events><Constraints>{}</Constraints></Instance></A>"""
    file.write_text(text.format(rule.format(0)))
    assert load("small").most_days == {"T1": 3}
    file.write_text(text.format(rule.format(2)))
    with pytest.raises(ValueError, match="does not have this rule: days"):
        load("small")
