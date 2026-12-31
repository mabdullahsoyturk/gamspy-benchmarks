from itertools import permutations, product

import gamspy as gp
import numpy as np
import pandas as pd
import pytest

from common.reference import Proven, Published
from miplib.ship_scheduling.data_loader import Data, load, read_set
from miplib.ship_scheduling.gamspy_model import build_model, get_slots, solve


def get_cargo(data: Data, slots: dict[int, int]) -> int:
    return sum(
        data.draft[slot - 1, ship - 1] * data.ships.loc[ship, "tonnes"]
        for ship, slot in slots.items()
    )


def is_possible(data: Data, slots: dict[int, int]) -> bool:
    """Check the schedule, slot by slot."""
    incoming = {
        ship: slot for ship, slot in slots.items() if data.ships["incoming"][ship]
    }
    outgoing = {ship: slot for ship, slot in slots.items() if ship not in incoming}
    for ship, slot in slots.items():
        if slot < data.ships["earliest"][ship] or not data.draft[slot - 1, ship - 1]:
            return False
    for (one, first), (two, second) in permutations(slots.items(), 2):
        if first <= second and second - first < data.separation[one - 1, two - 1]:
            return False
    for ships in (incoming, outgoing):
        for time in range(1, len(data.draft) + 1):
            busy = sum(
                tugs
                for ship, slot in ships.items()
                for tugs, length in data.tugs[ship - 1]
                if slot <= time < slot + length
            )
            if ships is outgoing and time in outgoing.values():
                [ship] = [ship for ship, slot in outgoing.items() if slot == time]
                not_ready = set()
                for before, slot in incoming.items():
                    longest = max(length for _, length in data.tugs[before - 1])
                    extra = data.extra_time[before - 1, ship - 1]
                    close = slot < time < slot + longest + extra
                    tugs = sum(tugs for tugs, _ in data.tugs[before - 1])
                    not_ready.add(tugs if close else 0)
                # All incoming ships must have the same number.
                if len(not_ready) > 1:
                    return False
                busy += sum(not_ready)
            if busy > data.max_tugs:
                return False
    return True


def check(data: Data, reference: Proven | Published):
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation < model.objective_value + 1
    assert reference.matches(model.objective_value)
    slots = get_slots(model).to_dict()
    assert is_possible(data, slots)
    assert get_cargo(data, slots) == reference.value


def test_default_instance():
    check(load(), Published(265650, "MIPLIB 2017, shipschedule3shipsi", True))


@pytest.mark.download
@pytest.mark.full_license
def test_incoming_ships():
    data = load("6ShipsMixed")
    check(data, Published(301650, "MIPLIB 2017, shipschedule6shipsmixi", True))


@pytest.mark.download
@pytest.mark.full_license
def test_eight_ships():
    data = load("8ShipsMixedUnconstr")
    check(data, Published(389100, "MIPLIB 2017, shipschedule8shipsmixuci", True))


@pytest.mark.parametrize(
    ("max_tugs", "earliest", "tonnes", "extra_time", "tugs"),
    [
        (3, [6, 1, 2, 4], [5, 6, 2, 3], [[1, 0], [-1, -2]], (2, 3)),
        (5, [6, 1, 2, 4], [5, 6, 2, 3], [[1, 0], [-1, -2]], (2, 3)),
        # Here the incoming ships need too many tugs at the same time.
        (4, [6, 1, 2, 4], [2, 3, 5, 6], [[1, 0], [-1, -2]], (2, 3)),
        # Here it matters when an outgoing ship is close to an incoming one.
        (6, [5, 6, 5, 1], [6, 5, 2, 4], [[-2, 1], [-2, 1]], (2, 3)),
        (6, [3, 6, 1, 2], [6, 4, 5, 1], [[0, -1], [-1, -2]], (2, 3)),
        # Here an incoming ship that doesn't sail must not matter.
        (8, [5, 6, 6, 3], [4, 3, 1, 6], [[-2, -2], [1, 0]], (2, 3)),
        # Here both incoming ships are close, but their tugs only count once.
        (7, [6, 6, 2, 4], [3, 5, 3, 3], [[-2, 2], [-1, 0]], (3, 3)),
    ],
)
def test_all_schedules(
    max_tugs: int,
    earliest: list[int],
    tonnes: list[int],
    extra_time: list[list[int]],
    tugs: tuple[int, int],
):
    """Compare with all schedules of two outgoing and two incoming ships.

    `tugs` are the number and the time of the tugs of the first incoming ship.
    """
    tide = np.array([0, 5, 7, 8, 9, 9, 8, 6, 3])
    data = Data(
        draft=np.column_stack([tide, np.minimum(tide, 8), tide, tide]),
        ships=pd.DataFrame(
            {
                "earliest": earliest,
                "tonnes": tonnes,
                "incoming": [False, False, True, True],
            },
            index=[1, 2, 3, 4],
        ),
        separation=np.array([[0, 2, 1, 1], [1, 0, 1, 2], [1, 1, 0, 1], [2, 1, 1, 0]]),
        max_tugs=max_tugs,
        tugs=[[(2, 4), (1, 2)], [(3, 3)], [tugs], [(1, 4), (2, 1)]],
        extra_time=np.pad(extra_time, ((2, 0), (0, 2))),
    )
    best = 0
    for chosen in product(range(10), repeat=4):
        slots = {ship: slot for ship, slot in enumerate(chosen, start=1) if slot}
        cargo = 0 if 1 in slots.values() else get_cargo(data, slots)
        if cargo > best and is_possible(data, slots):
            best = cargo
    check(data, Proven(int(best), "all schedules", integer=True))


def test_read_set():
    assert read_set({"set": [1, [3, 5]]}) == {1, 3, 4, 5}
