from dataclasses import replace
from itertools import combinations, combinations_with_replacement

import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from miplib.sailing_watch_schedule.data_loader import Data, load
from miplib.sailing_watch_schedule.gamspy_model import (
    build_row_model,
    get_rows,
    get_schedule,
    solve,
)


def check(data: Data, schedule: np.ndarray) -> int:
    """Check a schedule watch by watch, and count the watches of each sailor."""
    assert schedule.shape == (data.sailors, data.watches)
    for sailors in schedule.sum(axis=0):
        assert data.least <= sailors <= data.most
    for row in schedule:
        for watch in range(data.watches):
            ahead = [row[(watch + n) % data.watches] for n in range(data.window)]
            assert sum(ahead[:2]) <= 1
            assert sum(ahead) <= data.busy
    for one, two in combinations(schedule, 2):
        assert (one * two).any()
    [count] = set(schedule.sum(axis=1).tolist())
    return count


def test_sailing_watch_schedule():
    data = load()
    model, bound = solve(data)
    count = check(data, get_schedule(model))
    assert count == bound
    m = model.container
    assert (len(m["work"].records), len(m["together"].records)) == (8 * 28, 28 * 28)
    # MIPLIB has -8, because it only has models that minimize.
    assert Published(8, "MIPLIB 2017, wachplan", integer=True).matches(count)


def test_rows():
    """Count the rows in another way, with all choices of the watches."""
    data = replace(load(), watches=14)
    expected = 0
    for watches in combinations(range(14), 4):
        gaps = np.diff([*watches, watches[0] + 14])
        expected += (gaps >= 2).all() and (gaps + np.roll(gaps, 1) >= 6).all()
    assert len(get_rows(data, 4)) == expected > 0


@pytest.mark.parametrize(
    ("sailors", "watches", "least", "count"),
    [
        (4, 12, 0, 4),
        (4, 12, 1, 4),
        (5, 12, 0, 4),
        # Here two rows can have exactly one watch in common.
        (4, 10, 0, 3),
    ],
)
def test_row_model(sailors: int, watches: int, least: int, count: int):
    """Compare with all choices of rows."""
    data = replace(load(), sailors=sailors, watches=watches, least=least)
    rows = get_rows(data, count)
    possible = any(
        data.least <= min(sum(choice))
        and max(sum(choice)) <= data.most
        and all((one * two).any() for one, two in combinations(choice, 2))
        for choice in combinations_with_replacement(rows, sailors)
    )
    model = build_row_model(data, count)
    model.solve(solver="CPLEX")
    expected = "OptimalGlobal" if possible else "IntegerInfeasible"
    assert model.status == gp.ModelStatus[expected]


@pytest.mark.parametrize(("watches", "window"), [(5, 3), (8, 6)])
def test_schedule_starts_again(watches: int, window: int):
    """Only two watches are possible. A third one would be too close to the first."""
    data = Data(sailors=2, watches=watches, least=0, most=2, window=window, busy=2)
    model, bound = solve(data)
    assert check(data, get_schedule(model)) == bound == 2


def test_most_sailors():
    """Three watches for everybody are only possible with three sailors in a watch."""
    data = Data(sailors=3, watches=6, least=0, most=2, window=3, busy=2)
    for most, expected in ((2, 2), (3, 3)):
        model, bound = solve(replace(data, most=most))
        assert check(replace(data, most=most), get_schedule(model)) == expected
        assert bound == expected
