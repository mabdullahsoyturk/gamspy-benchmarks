from dataclasses import replace

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Proven, Published
from psplib.single_mode_rcpsp.data_loader import Data, load
from psplib.single_mode_rcpsp.gamspy_model import build_model, get_start_times
from psplib.single_mode_rcpsp.schedule import find_schedule

OPTIMAL = (
    "PSPLIB, optimal solutions for j30, https://www.om-db.wi.tum.de/psplib/"
    "download_solution.php?set=j30&mode=sm&type=opt"
)
BOUNDS = "PSPLIB, best known solution equal to lower bound, links in the README"


def check_schedule(data: Data, start: dict[int, int]) -> None:
    """Check that no job starts too early and that no resource is overused."""
    duration = data.durations.set_index("job")["duration"]
    assert sorted(start) == data.jobs
    for job, successor in data.precedence.itertuples(index=False, name=None):
        assert start[job] + duration[job] <= start[successor]

    capacity = data.capacity.set_index("resource")["capacity"]
    for time in data.times:
        running = [j for j in data.jobs if start[j] <= time < start[j] + duration[j]]
        used = data.usage[data.usage["job"].isin(running)]
        for resource, amount in used.groupby("resource")["amount"].sum().items():
            assert amount <= capacity[resource]


def find_shortest(
    durations: pd.DataFrame,
    precedence: pd.DataFrame,
    usage: pd.DataFrame,
    capacity: pd.DataFrame,
) -> float:
    """Return the length of the shortest project, without the model.

    Starting the jobs earlier never makes a project longer. So it is enough to try all
    possible orders, and to start each job as early as possible in this order.
    """
    duration = dict(durations.itertuples(index=False, name=None))
    limit = dict(capacity.itertuples(index=False, name=None))
    needs = {
        job: dict(table[["resource", "amount"]].itertuples(index=False, name=None))
        for job, table in usage.groupby("job")
    }
    before = precedence.groupby("successor")["job"].apply(set).to_dict()
    after = precedence.groupby("job")["successor"].apply(set).to_dict()
    # rest[job]: the project lasts at least this long after the start of the job
    rest = {}
    for job in sorted(duration, reverse=True):
        rest[job] = duration[job] + max(
            (rest[j] for j in after.get(job, ())), default=0
        )
    best = sum(duration.values())

    def fits(job: int, time: int, start: dict[int, int]) -> bool:
        return all(
            sum(
                needs.get(j, {}).get(resource, 0)
                for j, begin in start.items()
                if begin <= period < begin + duration[j]
            )
            + amount
            <= limit[resource]
            for resource, amount in needs.get(job, {}).items()
            for period in range(time, time + duration[job])
        )

    def add(start: dict[int, int], bound: int) -> None:
        nonlocal best
        if len(start) == len(duration):
            best = min(best, bound)
            return
        for job in duration.keys() - start.keys():
            earlier = before.get(job, set())
            if earlier <= start.keys():
                time = max((start[j] + duration[j] for j in earlier), default=0)
                while not fits(job, time, start):
                    time += 1
                if max(bound, time + rest[job]) < best:
                    add({**start, job: time}, max(bound, time + rest[job]))

    add({}, 0)
    return best


def test_example():
    data = load("example")
    model = build_model(data)
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    reference = Proven(18, "our own solve", integer=True)
    assert reference.matches(model.objective_value)
    start = get_start_times(model)
    check_schedule(data, start)
    assert start[data.jobs[-1]] == 18
    tables = data.durations, data.precedence, data.usage, data.capacity
    assert find_shortest(*tables) == 18
    # The first schedule isn't the best one.
    assert data.times[-1] > 18


@pytest.mark.download
def test_parser():
    data = load("j301_1")
    assert data.jobs == list(range(1, 33))
    assert data.durations["duration"].tolist()[:5] == [0, 8, 4, 6, 3]
    assert data.precedence.query("job == 1")["successor"].tolist() == [2, 3, 4]
    assert data.usage.query("job == 4").to_numpy().tolist() == [[4, "R4", 3]]
    assert data.capacity["resource"].tolist() == ["R1", "R2", "R3", "R4"]


def test_find_schedule():
    data = load("example")
    start = find_schedule(data.durations, data.precedence, data.usage, data.capacity)
    check_schedule(data, start)
    assert start[data.jobs[-1]] == data.times[-1]


def test_check_schedule_finds_mistakes():
    data = load("example")
    start = find_schedule(data.durations, data.precedence, data.usage, data.capacity)
    with pytest.raises(AssertionError):
        check_schedule(data, start | {data.jobs[-1]: 0})  # ends before it starts
    small = data.capacity.assign(capacity=data.capacity["capacity"] // 2)
    with pytest.raises(AssertionError):
        check_schedule(replace(data, capacity=small), start)


@pytest.mark.parametrize(
    ("name", "value", "source"),
    [
        pytest.param("j301_1", 43, OPTIMAL, marks=pytest.mark.download),
        pytest.param("j301_2", 47, OPTIMAL, marks=pytest.mark.download),
        pytest.param("j601_2", 68, BOUNDS, marks=pytest.mark.download),
        pytest.param("j902_1", 96, BOUNDS, marks=pytest.mark.download),
        pytest.param("j1205_1", 92, BOUNDS, marks=pytest.mark.download),
    ],
)
def test_single_mode_rcpsp(name, value, source):
    data = load(name)
    model = build_model(data)
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert Published(value, source, integer=True).matches(model.objective_value)

    start = get_start_times(model)
    check_schedule(data, start)
    assert start[data.jobs[-1]] == value
