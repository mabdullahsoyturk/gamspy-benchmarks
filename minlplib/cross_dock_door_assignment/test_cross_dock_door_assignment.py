from collections import Counter

import gamspy as gp
import numpy as np
import pytest

from common.reference import Proven, Published
from minlplib.cross_dock_door_assignment.data_loader import Data, load
from minlplib.cross_dock_door_assignment.gamspy_model import (
    build_model,
    get_doors,
    solve,
)


def find_lowest(data: Data) -> float:
    """Return the lowest cost, without the model, by trying all assignments."""

    def list_doors(goods: np.ndarray, capacity: np.ndarray) -> np.ndarray:
        """Return all ways to give each truck a door with enough capacity."""
        doors = np.indices((len(capacity),) * len(goods)).reshape(len(goods), -1).T
        used = [(goods * (doors == door)).sum(axis=1) for door in range(len(capacity))]
        return doors[(np.stack(used, axis=1) <= capacity).all(axis=1)]

    goods, distance = data.goods.to_numpy(), data.distance.to_numpy()
    strip = list_doors(goods.sum(axis=1), data.strip_capacity.to_numpy())
    stack = list_doors(goods.sum(axis=0), data.stack_capacity.to_numpy())
    trucks = np.arange(goods.shape[1])
    # For the doors of all origins: the cost of each destination at each stack door
    return min(
        (goods.T @ distance[one])[trucks, stack].sum(axis=1).min() for one in strip
    )


def test_all_assignments():
    assert find_lowest(load()) == 2479


@pytest.mark.parametrize(
    ("name", "cost"),
    [
        ("example", 2479),
        pytest.param("SetA_8x4S5", 5174, marks=pytest.mark.download),
        pytest.param("SetA_10x5S5", 6616, marks=pytest.mark.download),
    ],
)
def test_cross_dock_door_assignment(name: str, cost: int):
    data = load(name)
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1
    if name == "example":
        reference = Proven(cost, "our own solve", integer=True)
    else:
        reference = Published(cost, "[2] in the README, table 1", integer=True)
    assert reference.matches(model.objective_value)

    # Move all goods between the doors of the trucks.
    doors = get_doors(model)
    assert doors.keys() == {*data.goods.index, *data.goods.columns}
    total, load_of_door = 0, Counter()
    for origin, row in data.goods.iterrows():
        for destination, goods in row.items():
            strip, stack = doors[origin], doors[destination]
            total += goods * data.distance.loc[strip, stack]
            load_of_door.update({strip: goods, stack: goods})
    assert total == model.objective_value
    for capacity in (data.strip_capacity, data.stack_capacity):
        assert all(load_of_door[door] <= most for door, most in capacity.items())
