import dataclasses
import itertools
from collections.abc import Iterator

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Bounded, Published
from miplib.maritime_inventory_routing.data_loader import Data, load
from miplib.maritime_inventory_routing.gamspy_model import (
    build_model,
    solve_at_once,
    solve_in_steps,
)

PUBLISHED = {
    120: Published(33809, "MIRPLib, LR1_DR02_VC01_V6a, 120 periods"),
    180: Published(52167, "MIRPLib, LR1_DR02_VC01_V6a, 180 periods"),
    360: Published(108141, "MIRPLib, LR1_DR02_VC01_V6a, 360 periods"),
}

# A visit has a day, a ship class, a port, and the next port or None
Visit = tuple[int, str, str, str | None]

PORTS = ["home", "north", "south"]
SMALL = Data(
    ports=pd.DataFrame(
        {
            "loading": [True, False, False],
            "fee": [8, 9, 2],
            "berths": [1, 1, 1],
            "capacity": [17, 12, 10],
            "stock": [10, 8, 2],
        },
        index=PORTS,
    ),
    rate=pd.DataFrame([[4] * 9, [2] * 9, [3] * 9], index=PORTS, columns=range(9)),
    classes=pd.DataFrame(
        {"capacity": [8, 6], "cost": [2, 1.5], "discount": [0.25, 0.5]},
        index=["large", "small"],
    ),
    ships=pd.Series({("large", "home", 1): 1, ("small", "home", 1): 1}),
    distance=pd.DataFrame(
        [[0, 10, 14], [10, 0, 9], [14, 9, 0]], index=PORTS, columns=PORTS
    ),
    travel_days={
        "large": pd.DataFrame(
            [[0, 2, 3], [2, 0, 1], [3, 1, 0]], index=PORTS, columns=PORTS
        ),
        "small": pd.DataFrame(
            [[0, 3, 4], [3, 0, 2], [4, 2, 0]], index=PORTS, columns=PORTS
        ),
    },
    lost_cost=30,
    lost_discount=0.95,
    reward=0.5,
)


def cost(data: Data, visits: list[Visit]) -> float:
    """Follow the stocks for these visits. Return infinity if a rule is broken."""
    total = 0.0
    for (_, port, _), number in data.ships.items():
        total += number * data.ports.loc[port, "fee"]
    for day, name, port, after in visits:
        ship = data.classes.loc[name]
        if after is None:
            total -= data.reward * (len(data.rate.columns) - 1 - day)
        else:
            loaded = data.ports.loc[port, "loading"]
            km_cost = ship["cost"] * (1 if loaded else 1 - ship["discount"])
            total += data.distance.loc[port, after] * km_cost
            total += data.ports.loc[after, "fee"]

    cargo = data.classes["capacity"].to_dict()
    for name, port in data.ports.iterrows():
        stock = port["stock"]
        for day in data.rate.columns:
            here = [cargo[visit[1]] for visit in visits if visit[::2] == (day, name)]
            if len(here) > port["berths"]:
                return float("inf")
            rate = data.rate.loc[name, day]
            if port["loading"]:
                stock += rate - sum(here)
                lost = max(0, stock - port["capacity"])
                stock -= lost
            else:
                stock += sum(here) - rate
                lost = max(0, -stock)
                stock += lost
            if not 0 <= stock <= port["capacity"]:
                return float("inf")
            total += lost * data.lost_cost * data.lost_discount**day
    return total


def schedules(data: Data, name: str, port: str, day: int) -> Iterator[list[Visit]]:
    """Return all ways to use a ship that is in this port on this day."""
    last = data.rate.columns[-1]
    for start in range(day, last + 1):
        yield [(start, name, port, None)]
        for after in data.ports.index:
            if data.ports.loc[after, "loading"] != data.ports.loc[port, "loading"]:
                arrival = start + int(data.travel_days[name].loc[port, after])
                for rest in schedules(data, name, after, arrival):
                    yield [(start, name, port, after), *rest]


def cheapest(data: Data) -> float:
    """Try all combinations of schedules, without a solver."""
    ways = [list(schedules(data, *ship)) for ship in data.ships.index]
    return min(
        cost(data, [visit for part in parts for visit in part])
        for parts in itertools.product(*ways)
    )


def read_visits(m: gp.Container) -> list[Visit]:
    visits: list[Visit] = []
    for (name, port, after, day), number in m["trip"].toDict().items():
        visits += [(int(day), name, port, after)] * round(number)
    for (name, port, day), number in m["last_visit"].toDict().items():
        visits += [(int(day), name, port, None)] * round(number)
    return visits


def check_ships(data: Data, visits: list[Visit]) -> None:
    """Check that a ship is there for each visit."""
    changes = [(day, *key, number) for (*key, day), number in data.ships.items()]
    for day, name, port, after in visits:
        changes.append((day, name, port, -1))
        if after is not None:
            arrival = day + data.travel_days[name].loc[port, after]
            changes.append((arrival, name, after, 1))
    table = pd.DataFrame(changes, columns=["day", "class", "port", "ships"])
    table = table.groupby(["class", "port", "day"])["ships"].sum()
    present = table.groupby(["class", "port"]).cumsum()
    assert present.min() >= 0
    assert table.sum() == 0


@pytest.fixture(scope="module")
def best() -> float:
    return cheapest(SMALL)


def test_small(best: float):
    model = build_model(SMALL)
    bound = solve_at_once(model)
    assert model.status == gp.ModelStatus.OptimalGlobal
    visits = read_visits(model.container)
    check_ships(SMALL, visits)
    assert model.objective_value == pytest.approx(best)
    assert best == pytest.approx(719.1006)
    assert bound == pytest.approx(best)
    assert cost(SMALL, visits) == pytest.approx(best)


def test_steps(best: float):
    """The method for the large instances finds a valid plan, but not the best one."""
    model = build_model(SMALL)
    solve_in_steps(model, window=6, step=3)
    visits = read_visits(model.container)
    check_ships(SMALL, visits)
    assert cost(SMALL, visits) == pytest.approx(model.objective_value)
    assert best <= model.objective_value <= 1.07 * best


def late(day: int) -> Data:
    """Both ships start in the loading port on this day."""
    ships = pd.Series({("large", "home", day): 1, ("small", "home", day): 1})
    return dataclasses.replace(SMALL, ships=ships)


def test_late_start():
    """Both ships end with a visit, and the port has only one berth."""
    data = late(7)
    model = build_model(data)
    solve_at_once(model)
    assert model.status == gp.ModelStatus.OptimalGlobal
    best = cheapest(data)
    assert best == pytest.approx(1360.6498, abs=1e-4)
    assert model.objective_value == pytest.approx(best)
    assert cost(data, read_visits(model.container)) == pytest.approx(best)


def test_no_plan():
    """Both ships arrive on the last day, but only one can visit the port."""
    data = late(8)
    assert cheapest(data) == float("inf")
    model = build_model(data)
    solve_at_once(model)
    assert model.status in (
        gp.ModelStatus.InfeasibleGlobal,
        gp.ModelStatus.IntegerInfeasible,
        gp.ModelStatus.InfeasibleNoSolution,
    )


@pytest.mark.download
def test_data():
    data = load("LR1_DR02_VC05_V8a", days=360)
    assert data.classes["capacity"].to_list() == [300, 260, 220, 180, 150]
    assert data.ships.sum() == 8
    assert data.rate.shape == (3, 360)
    assert data.ports["loading"].to_list() == [True, False, False]
    assert data.ports.iloc[0][["fee", "berths", "capacity", "stock"]].to_list() == [
        36,
        1,
        552,
        276,
    ]
    assert data.distance.iloc[0, 1] == 5581.37
    assert data.ships[("Vessel_Class_0", "DischargeRegion_0_Port_0", 3)] == 1


@pytest.mark.download
@pytest.mark.full_license
@pytest.mark.parametrize("days", PUBLISHED)
def test_one_class(days: int):
    data = load("LR1_DR02_VC01_V6a", days)
    model = build_model(data)
    solve_at_once(model)
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert PUBLISHED[days].matches(model.objective_value)
    visits = read_visits(model.container)
    check_ships(data, visits)
    assert cost(data, visits) == pytest.approx(model.objective_value)


@pytest.mark.download
@pytest.mark.full_license
def test_five_classes():
    """The best known bound is 36,088, and the best known solution 36,536.64."""
    data = load("LR1_DR02_VC05_V8a", days=120)
    model = build_model(data)
    solve_in_steps(model)
    assert Bounded(36088, 38000, "MIRPLib and arXiv:2505.13522").matches(
        model.objective_value
    )
    visits = read_visits(model.container)
    check_ships(data, visits)
    assert cost(data, visits) == pytest.approx(model.objective_value)
