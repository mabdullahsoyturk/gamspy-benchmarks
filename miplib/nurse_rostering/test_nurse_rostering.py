from dataclasses import replace
from datetime import date
from itertools import groupby, product

import gamspy as gp
import pytest

from common.reference import Proven, Published
from miplib.nurse_rostering.data_loader import Contract, Data, load
from miplib.nurse_rostering.gamspy_model import build_model, solve


def compute_points(data: Data, nurse: str, plan: tuple[str, ...]) -> int:
    """Count the points of a nurse. The plan has one shift, or "None", for each day."""
    contract = data.contracts[nurse]
    works = [shift != "None" for shift in plan]
    total = 0

    def outside(limits: tuple[int, int], value: int) -> int:
        return max(0, limits[0] - value, value - limits[1])

    total += outside(contract.shifts, sum(works))
    for busy, days in groupby(works):
        total += outside(contract.work if busy else contract.free, len(list(days)))

    weekends = [
        plan[day : day + 2]
        for day in range(data.days - 1)
        if data.get_weekday(day) == "Saturday"
    ]
    for one, two in weekends:
        total += (one == "None") != (two == "None")
        if one != two:
            total += (one != "None") + (two != "None")
    if contract.weekends:
        busy = [weekend != ("None", "None") for weekend in weekends]
        rows = [len(list(row)) for on, row in groupby(busy) if on]
        total += sum(max(0, row - contract.weekends) for row in rows)

    for number in contract.patterns:
        pattern = data.patterns[number]
        for first in range(data.days - len(pattern) + 1):
            total += all(
                weekday in ("Any", data.get_weekday(first + i))
                and (plan[first + i] == shift or (shift == "Any" and works[first + i]))
                for i, (weekday, shift) in enumerate(pattern)
            )
    total += sum(works[day] for one, day in data.days_off if one == nurse)
    total += sum(plan[day] == s for one, s, day in data.shifts_off if one == nurse)
    return total


def check(data: Data, reference: Proven | Published):
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1 + 1e-6
    assert reference.matches(model.objective_value)

    x = model.container["x"].toDense().round()
    assert (x.sum(axis=2) <= 1).all()
    for day, nurses in enumerate(x.sum(axis=0)):
        weekday = data.get_weekday(day)
        cover = [data.cover.get((weekday, shift), 0) for shift in data.shifts]
        assert nurses.tolist() == cover
    total = 0
    for nurse, table in zip(data.contracts, x, strict=True):
        plan = tuple(
            next((s for s, on in zip(data.shifts, day, strict=True) if on), "None")
            for day in table
        )
        total += compute_points(data, nurse, plan)
    assert total == round(model.objective_value)


def find_best(data: Data) -> int:
    """Return the fewest points for two nurses by trying all plans of the first one.

    The second nurse has all shifts that are left.
    """
    names = [*data.shifts, "None"]
    costs = {
        nurse: {
            plan: compute_points(data, nurse, plan)
            for plan in product(names, repeat=data.days)
        }
        for nurse in data.contracts
    }
    first, second = costs.values()
    cover = [
        sorted(
            shift
            for shift in data.shifts
            for _ in range(data.cover.get((data.get_weekday(day), shift), 0))
        )
        for day in range(data.days)
    ]
    best = 10**9
    for plan, points in first.items():
        rest = []
        for shift, needed in zip(plan, cover, strict=True):
            left = list(needed)
            if shift != "None":
                if shift not in left:
                    break
                left.remove(shift)
            if len(left) > 1:
                break
            rest.append(left[0] if left else "None")
        else:
            best = min(best, points + second[tuple(rest)])
    return best


CONTRACT = Contract(shifts=(2, 4), work=(2, 3), free=(1, 2), weekends=None, patterns=[])
# Two nurses with the shifts E and N, from Friday to Thursday
WEEK = Data(
    first_day=date(2010, 1, 1),
    days=7,
    shifts=["E", "N"],
    cover={
        ("Friday", "N"): 1,
        ("Saturday", "E"): 1,
        ("Sunday", "E"): 1,
        ("Sunday", "N"): 1,
        ("Monday", "N"): 1,
        ("Wednesday", "E"): 1,
        ("Thursday", "N"): 1,
    },
    contracts={"a": CONTRACT, "b": CONTRACT},
    patterns=[
        [("Friday", "N"), ("Saturday", "None"), ("Sunday", "None")],
        [("Any", "E"), ("Any", "N")],
        [("Friday", "None"), ("Saturday", "Any"), ("Sunday", "Any")],
    ],
    days_off=[],
    shifts_off=[],
)


@pytest.mark.parametrize(
    "data",
    [
        WEEK,
        replace(
            WEEK,
            contracts={
                "a": replace(CONTRACT, patterns=[0, 1, 2]),
                "b": replace(CONTRACT, patterns=[1]),
            },
        ),
        replace(
            WEEK,
            days_off=[("a", 1), ("a", 2), ("b", 4), ("b", 5)],
            shifts_off=[("b", "N", 0), ("b", "E", 1), ("a", "N", 6)],
        ),
        replace(
            WEEK,
            contracts={
                "a": replace(CONTRACT, shifts=(1, 1), work=(1, 1), free=(4, 6)),
                "b": replace(CONTRACT, shifts=(6, 7), work=(4, 5), free=(3, 4)),
            },
        ),
        # From Sunday to Saturday, so both weekends are only half there
        replace(
            WEEK,
            first_day=date(2010, 1, 3),
            contracts={
                "a": replace(CONTRACT, work=(1, 3), patterns=[0]),
                "b": replace(CONTRACT, work=(1, 3), free=(1, 4)),
            },
        ),
        # From Saturday to Sunday of the next week, with one weekend in a row at most
        replace(
            WEEK,
            first_day=date(2010, 1, 2),
            days=9,
            cover={
                ("Saturday", "E"): 1,
                ("Sunday", "E"): 1,
                ("Sunday", "N"): 1,
                ("Wednesday", "E"): 1,
            },
            contracts={
                "a": replace(CONTRACT, weekends=1, patterns=[2]),
                "b": replace(CONTRACT, weekends=1, work=(1, 2), free=(1, 6)),
            },
        ),
    ],
)
def test_all_plans(data: Data):
    check(data, Proven(find_best(data), "all plans", integer=True))


@pytest.mark.download
@pytest.mark.full_license
@pytest.mark.parametrize(("name", "points"), [("sprint02", 58), ("sprint_late03", 48)])
def test_instances(name: str, points: int):
    check(load(name), Published(points, "MIPLIB 2017", integer=True))


@pytest.mark.download
def test_data():
    data = load("sprint_late03")
    assert (data.days, data.get_weekday(0)) == (28, "Friday")
    assert data.shifts == ["E", "L", "D", "N"]
    assert len(data.contracts) == 10
    # Two contracts have a limit for the weekends. In the third one, it costs nothing.
    assert [c.weekends for c in data.contracts.values()].count(3) == 5
    assert data.contracts["0"].work == (3, 5)
    assert data.contracts["0"].patterns == list(range(9))
    assert len(data.days_off) == 100
    assert len(data.shifts_off) == 50
    assert data.cover["Monday", "E"] == 3
