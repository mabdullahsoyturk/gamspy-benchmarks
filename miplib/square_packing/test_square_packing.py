from itertools import combinations, permutations, product

import gamspy as gp
import pytest

from common.reference import Proven
from miplib.square_packing.data_loader import RECTANGLES, load
from miplib.square_packing.gamspy_model import build_model, find_square, solve


def check(rectangles: list[tuple[int, int]], reference: Proven):
    model = build_model(rectangles)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1 + 1e-6
    assert reference.matches(model.objective_value)

    m = model.container
    corners, turns = m["position"].toDense(), m["turn"].toDense()
    placed = []
    for sides, (x, y), turn in zip(rectangles, corners, turns, strict=True):
        width, height = sides if turn < 0.5 else sides[::-1]
        placed.append((x, y, x + width, y + height))
    size = model.objective_value + 1e-4
    assert all(min(box) >= 0 and max(box) <= size for box in placed)
    for one, two in combinations(placed, 2):
        assert (
            one[2] <= two[0] + 1e-4
            or two[2] <= one[0] + 1e-4
            or one[3] <= two[1] + 1e-4
            or two[3] <= one[1] + 1e-4
        )


def find_best(rectangles: list[tuple[int, int]]) -> int:
    """Return the smallest square by trying all sequence pairs.

    Two orders of the rectangles describe a packing: a rectangle is left of another one
    if it is earlier in both orders, and below it if it is only earlier in the second.
    """
    count = range(len(rectangles))
    best = 10**9
    for first, second in product(permutations(count), repeat=2):
        place = {number: position for position, number in enumerate(first)}
        for turns in product([1, -1], repeat=len(rectangles)):
            sides = [
                rectangle[::turn]
                for rectangle, turn in zip(rectangles, turns, strict=True)
            ]
            x, y = {}, {}
            for number in second:
                left = [x[other] for other in x if place[other] < place[number]]
                below = [y[other] for other in y if place[other] > place[number]]
                x[number] = max(left, default=0) + sides[number][0]
                y[number] = max(below, default=0) + sides[number][1]
            best = min(best, max(*x.values(), *y.values()))
    return best


@pytest.mark.parametrize(
    "rectangles",
    [
        # Both can only be in a square of 5 if one of them is turned.
        [(5, 2), (3, 5)],
        [(4, 1), (4, 1), (3, 2), (2, 3)],
        [(118, 84), (356, 118), (132, 140), (370, 182)],
        [(7, 3), (2, 6), (5, 5), (4, 4)],
    ],
)
def test_all_packings(rectangles: list[tuple[int, int]]):
    check(rectangles, Proven(find_best(rectangles), "all packings", integer=True))


@pytest.mark.parametrize(("number", "side"), [("7", 578), ("8", 600)])
def test_first_rectangles(number: str, side: int):
    check(load(number), Proven(side, "CPLEX", integer=True))


def test_find_square():
    # Three shelves with heights 3, 2 and 1
    assert find_square([(3, 6), (2, 6), (6, 1)]) == 6
    assert find_square([(1, 5), (5, 1), (2, 2)]) == 5
    assert find_square(RECTANGLES) >= 1076


def test_data():
    assert len(RECTANGLES) == 33
    assert sum(width * height for width, height in RECTANGLES) == 1_149_192
