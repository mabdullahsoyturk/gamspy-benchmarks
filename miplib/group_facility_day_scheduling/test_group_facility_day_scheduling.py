from collections import Counter
from itertools import product

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Proven, Published
from miplib.group_facility_day_scheduling.data_loader import Data, load, read_set
from miplib.group_facility_day_scheduling.gamspy_model import (
    build_model,
    get_schedule,
    solve,
)


def compute_cost(data: Data, places: dict[str, tuple[int, int]]) -> int | None:
    """Return the cost of a schedule, or None if it breaks a rule.

    A place is a facility and a day.
    """
    kinds: dict[tuple[int, int], int] = {}
    delay = 0
    for item, kind, produced, deadline in data.items.itertuples():
        facility, day = places[item]
        if (item, facility) not in data.allowed or not produced < day <= data.days:
            return None
        if kinds.setdefault((facility, day), kind) != kind:
            return None
        delay += max(0, day - deadline)
    if max(Counter(day for _, day in places.values()).values()) > data.max_items:
        return None
    return len(kinds) + 100 * delay


def check(data: Data, reference: Proven | Published):
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1
    assert reference.matches(model.objective_value)
    schedule = get_schedule(model)
    assert sorted(schedule.index) == sorted(data.items.index)
    places = dict(zip(schedule.index, schedule.itertuples(index=False), strict=True))
    assert compute_cost(data, places) == reference.value


def test_default_instance():
    check(load(), Published(5, "MIPLIB 2017, gfd-schedulen25f5d20m10k3i", True))


@pytest.mark.download
@pytest.mark.full_license
def test_larger_instance():
    data = load("n55f2d50m30k3")
    check(data, Published(6, "MIPLIB 2017, gfd-schedulen55f2d50m30k3i", True))


@pytest.mark.parametrize("max_items", [2, 3])
@pytest.mark.parametrize("facilities", [1, 2])
def test_all_schedules(max_items: int, facilities: int):
    names = ["a", "b", "c", "d", "e"]
    items = pd.DataFrame(
        {
            "kind": [1, 1, 2, 2, 1],
            "produced": [0, 1, 0, 0, 0],
            # With one facility, "a" and "c" can't both be on day 1.
            "deadline": [1, 2, 1, 3, 3],
        },
        index=names,
    )
    allowed = [(name, 1) for name in names]
    if facilities == 2:
        allowed += [("a", 2), ("c", 2), ("d", 2)]
    data = Data(facilities, 4, max_items, items, allowed)
    places = {
        name: [(f, day) for item, f in allowed if item == name for day in range(1, 5)]
        for name in names
    }
    costs = [
        compute_cost(data, dict(zip(names, chosen, strict=True)))
        for chosen in product(*places.values())
    ]
    best = min(cost for cost in costs if cost is not None)
    assert (best > 100) == (facilities == 1)
    check(data, Proven(best, "all schedules", integer=True))


def test_read_set():
    assert read_set({"set": [1, [3, 5]]}) == [1, 3, 4, 5]
