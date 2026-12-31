from itertools import pairwise, permutations

import gamspy as gp
import numpy as np
import pytest

from common.reference import Proven, Published
from miplib.gold_collection.data_loader import Data, load
from miplib.gold_collection.gamspy_model import build_model, get_route, solve


def get_fuel(data: Data, route: list[int]) -> int:
    return sum(data.fuel[one - 1, two - 1] for one, two in pairwise(route))


def check(data: Data, gold: Proven | Published, fuel: int | None = None):
    model = build_model(data)
    solve(model)
    assert model.status == gp.ModelStatus.OptimalGlobal
    route = get_route(model, data)
    assert route[0] == data.start
    assert route[-1] == data.end
    assert len(set(route)) == len(route)
    used = get_fuel(data, route)
    assert used <= data.tank
    total = sum(data.gold[house - 1] for house in route)
    assert gold.matches(total)
    # The objective has the fuel as a fraction of one piece of gold.
    assert model.objective_value == pytest.approx(total - used / (data.tank + 1))
    if fuel is not None:
        assert used == fuel


def test_default_instance():
    check(load(), Proven(832, "CPLEX", integer=True))


@pytest.mark.download
@pytest.mark.full_license
def test_published_value():
    data = load("mario_t_hard_5")
    check(data, Published(4482, "MIPLIB 2017, mario-t-hard5i", integer=True))


@pytest.mark.parametrize("tank", [600, 2000, 3565, 3566])
def test_all_routes(tank: int):
    """Compare with all routes through eight houses."""
    data = load()
    small = Data(
        start=1, end=2, tank=tank, fuel=data.fuel[:8, :8], gold=[5, 3, *data.gold[2:8]]
    )
    routes = [
        [1, *houses, 2]
        for number in range(7)
        for houses in permutations(range(3, 9), number)
    ]
    gold, fuel = max(
        (sum(small.gold[house - 1] for house in route), -used)
        for route in routes
        if (used := get_fuel(small, route)) <= tank
    )
    check(small, Proven(gold, "all routes", integer=True), -fuel)


def test_circle():
    """Without the constraints for circles, the last three houses would be one."""
    fuel = np.full((5, 5), 50)
    fuel[0, 1] = 1
    fuel[2, 3] = fuel[3, 4] = fuel[4, 2] = 1
    data = Data(start=1, end=2, tank=20, fuel=fuel, gold=[0, 0, 9, 9, 9])
    check(data, Proven(0, "no other route", integer=True), 1)


def test_more_circles():
    """The second solve finds another circle, and the third one keeps both."""
    fuel = np.full((8, 8), 50)
    fuel[0, 1] = 1
    for houses, cost in (([2, 3, 4], 1), ([5, 6, 7], 2)):
        for one in houses:
            for two in houses:
                if one != two:
                    fuel[one, two] = cost
    data = Data(start=1, end=2, tank=8, fuel=fuel, gold=[0, 0, 9, 9, 9, 8, 8, 8])
    check(data, Proven(0, "no other route", integer=True), 1)
