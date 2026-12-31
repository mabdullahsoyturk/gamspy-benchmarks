from dataclasses import replace
from itertools import pairwise

import gamspy as gp
import numpy as np
import pytest

from common.reference import Proven, Published
from miplib.train_rescheduling.data_loader import Data, load
from miplib.train_rescheduling.gamspy_model import build_model, get_timetable, solve


def check(data: Data, reference: Proven | Published):
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1
    assert reference.matches(model.objective_value)

    arrive, depart, cutoff, on_train = (
        get_timetable(model, name).to_numpy()
        for name in ("arrive", "depart", "cutoff", "on_train")
    )
    assert (on_train[:, -1] * arrive[:, -1]).sum() == reference.value

    # The trains follow the rules.
    planned, late = data.planned, data.delayed - 1
    assert (depart[:, :-1] >= planned[:, :-1]).all()
    on_time = planned[:, :-1] <= data.delay_start
    assert (depart[:, :-1][on_time] == planned[:, :-1][on_time]).all()
    assert (depart >= arrive).all()
    assert (arrive[:, 1:] >= depart[:, :-1] + data.travel).all()
    for one, two in pairwise(range(len(planned))):
        assert depart[one, 0] < depart[two, 0]
        assert (depart[one, 1:-1] + 2 <= arrive[two, 1:-1]).all()
    stop = next(j for j, time in enumerate(planned[late]) if time > data.delay_start)
    assert depart[late, stop] >= data.delay_start + data.delay
    if stop and data.delay_start < planned[late, stop - 1] + data.travel[stop - 1]:
        time = arrive[late, stop] - depart[late, stop - 1]
        assert time >= data.travel[stop - 1] + data.delay

    # People get on in the order in which they came.
    for j in range(1, len(data.travel)):
        final, since = planned[-1, j], data.first_passenger[j]
        for i in range(len(planned)):
            people = (cutoff[i, j] - since) * data.passengers[j]
            assert check_boarding(
                data,
                j,
                since,
                cutoff[i, j],
                on_train[i, j - 1],
                depart[i, j] - arrive[i, j],
                depart[i, j],
            )
            assert on_train[i, j] == on_train[i, j - 1] + people
            since = cutoff[i, j]
        assert since == final


def check_boarding(
    data: Data, j: int, since: int, until: int, before: int, wait: int, departure: int
) -> bool:
    """Check that the people who came in this time can get on, and nobody else."""
    final = data.planned[-1, j]
    if not since <= until <= min(departure, final):
        return False
    people = (until - since) * data.passengers[j]
    in_minute = 20 if data.capacity - before < 100 else 50
    enough = before + people <= data.capacity and people <= in_minute * wait
    is_full = before + people + data.passengers[j] > data.capacity
    return enough and (since == until or until in (departure, final) or is_full)


def compute_arrival(data: Data) -> int:
    """Try all times, train by train, for a line with one stop in the middle."""
    assert len(data.travel) == 2
    to_middle, to_end = data.travel
    planned, late = data.planned, data.delayed - 1
    final, horizon = planned[-1, 1], planned.max() + data.delay + 30
    # Departure from both stations and the last minute of people that got on.
    states = {(-1, -2, data.first_passenger[1]): 0}
    for i in range(len(planned)):
        start, middle = planned[i, 0], planned[i, 1]
        new: dict[tuple[int, int, int], int] = {}
        for (first, second, since), total in states.items():
            # An early departure from the first station is never worse.
            leave, extra = max(start, first + 1), 0
            if i == late and start > data.delay_start:
                leave = max(leave, data.delay_start + data.delay)
            elif i == late and data.delay_start < start + to_middle:
                extra = data.delay
            if start <= data.delay_start and leave != start:
                continue
            arrive = max(leave + to_middle + extra, second + 2)
            earliest = max(arrive, middle)
            if i == late and start <= data.delay_start < middle:
                earliest = max(earliest, data.delay_start + data.delay)
            # Before the delay, all trains are on time.
            on_time = middle <= data.delay_start
            for depart in range(earliest, middle + 1 if on_time else horizon):
                for until in range(since, final + 1):
                    if check_boarding(
                        data, 1, since, until, 0, depart - arrive, depart
                    ):
                        people = (until - since) * data.passengers[1]
                        state = (leave, depart, until)
                        end = depart + to_end
                        # The delay can also be at the last station, or on the way.
                        if i == late and middle <= data.delay_start:
                            on_way = data.delay_start < middle + to_end
                            end = max(
                                end + data.delay * on_way,
                                data.delay_start + data.delay,
                            )
                        cost = total + people * end
                        new[state] = min(cost, new.get(state, cost))
        states = new
    return min(cost for (_, _, until), cost in states.items() if until == final)


@pytest.mark.parametrize(
    ("capacity", "delay", "passengers", "delay_start"),
    [
        (500, 5, 10, 5),
        (110, 12, 10, 12),
        (120, 3, 12, 2),
        # These show a wrong number of people who get on in a minute.
        (90, 5, 7, 6),
        (500, 9, 31, 7),
        # The delayed train leaves the first station after the planned time of the next.
        (500, 15, 10, 9),
        # These show mistakes at the limits: a train that is almost full, space for
        # exactly 100 people, and a planned departure when the delay starts.
        (80, 5, 7, 10),
        (100, 5, 10, 8),
        # After a long delay, the arrival needs more binary digits.
        (500, 60, 10, 5),
        # The delay starts on the way to the last station, or when a train is there.
        (500, 5, 10, 19),
        (500, 5, 10, 23),
    ],
)
def test_all_times(capacity: int, delay: int, passengers: int, delay_start: int):
    data = replace(
        load("instance.1"),
        capacity=capacity,
        delay=delay,
        delay_start=delay_start,
        passengers=[0, passengers, 0],
    )
    # The program has numpy integers.
    best = int(compute_arrival(data))
    check(data, Proven(best, "all times", integer=True))


def test_default_instance():
    check(load(), Published(28290, "MIPLIB 2017, traininstance6", integer=True))


@pytest.mark.download
def test_larger_instance():
    data = load("instance.2")
    check(data, Published(71820, "MIPLIB 2017, traininstance2", integer=True))


def test_data():
    data = load()
    assert np.array_equal(data.planned[0], [0, 8, 16, 24])
    assert data.travel == [5, 5, 5]
    assert (data.capacity, data.passengers, data.first_passenger) == (
        500,
        [0, 10, 10, 0],
        [0, 0, 6, 0],
    )
    assert (data.delayed, data.delay_start, data.delay) == (2, 15, 5)
