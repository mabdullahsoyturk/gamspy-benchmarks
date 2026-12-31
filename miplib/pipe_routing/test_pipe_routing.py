from itertools import pairwise

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Proven, Published
from miplib.pipe_routing.data_loader import MOST_LEGS, Data, load
from miplib.pipe_routing.gamspy_model import build_model, get_points, solve

Point = tuple[int, ...]
DIRECTIONS = {
    sign + axis: tuple((1 if sign == "+" else -1) * (axis == other) for other in "xyz")
    for sign in "+-"
    for axis in "xyz"
}


def is_free(data: Data, one: Point, two: Point, ignored: set[int]) -> bool:
    """Check that the leg between two points has enough distance to all obstacles."""
    radius = data.pipe["diameter"] // 2
    for number, *corners, gap in data.obstacles.itertuples():
        if number not in ignored and all(
            min(a, b) - radius - gap < high and max(a, b) + radius + gap > low
            for a, b, low, high in zip(one, two, corners[:3], corners[3:], strict=True)
        ):
            return False
    return True


def get_support_cost(data: Data, point: Point) -> float:
    """Return the lowest cost for a support, or infinity if the point has no zone."""
    x, y, z = point
    bottom = x, y, z - data.pipe["diameter"] // 2
    costs = [
        cost
        for _, *corners, cost in data.zones.itertuples()
        if all(
            low <= value <= high
            for value, low, high in zip(bottom, corners[:3], corners[3:], strict=True)
        )
    ]
    return min(costs, default=float("inf"))


def get_lengths(data: Data, is_end: bool) -> tuple[int, int]:
    """Return the shortest and longest length of a leg."""
    pipe = data.pipe
    if is_end:
        return max(pipe["shortest"], pipe["shortest_end"]), pipe["longest_end"]
    return pipe["shortest"], 10**9


def compute_cost(data: Data, points: list[Point]) -> float:
    """Check all rules for the pipe, and return its cost."""
    pipe = data.pipe
    assert points[0] == tuple(pipe[["start_x", "start_y", "start_z"]])
    assert points[-1] == tuple(pipe[["end_x", "end_y", "end_z"]])
    legs = list(pairwise(points))
    assert 3 <= len(legs) <= MOST_LEGS
    names, total = [], 0
    for number, (one, two) in enumerate(legs):
        steps = [b - a for a, b in zip(one, two, strict=True)]
        (axis,) = (k for k in range(3) if steps[k])
        names.append(("+" if steps[axis] > 0 else "-") + "xyz"[axis])
        length = abs(steps[axis])
        is_last = number == len(legs) - 1
        shortest, longest = get_lengths(data, is_last or number == 0)
        assert shortest <= length <= longest
        ignored = {pipe["start_box"]} if number == 0 else set()
        ignored |= {pipe["end_box"]} if is_last else set()
        assert is_free(data, one, two, ignored)
        total += pipe["unit_cost"] * length
        if number > 0:
            total += pipe["bend_cost"] + get_support_cost(data, one)
    assert (names[0], names[-1]) == (pipe["start_direction"], pipe["end_direction"])
    assert all(one[1] != two[1] for one, two in pairwise(names))
    return total


def find_best(data: Data) -> float:
    """Return the lowest cost with all ways on the grid, one leg after the other."""
    pipe = data.pipe
    goal = tuple(pipe[["end_x", "end_y", "end_z"]])
    best = float("inf")
    costs = {(tuple(pipe[["start_x", "start_y", "start_z"]]), None): 0}
    for number in range(1, MOST_LEGS + 1):
        following = {}
        for (point, before), cost in costs.items():
            for name, step in DIRECTIONS.items():
                if before and before[1] == name[1]:
                    continue
                if number == 1 and name != pipe["start_direction"]:
                    continue
                extra = 0
                if number > 1:
                    extra = pipe["bend_cost"] + get_support_cost(data, point)
                for length in range(1, 100):
                    after = tuple(
                        p + length * d for p, d in zip(point, step, strict=True)
                    )
                    if any(
                        not low <= value <= high
                        for value, (low, high) in zip(
                            after, data.area.values(), strict=True
                        )
                    ):
                        break
                    new = cost + extra + length * pipe["unit_cost"]
                    ignored = {pipe["start_box"]} if number == 1 else set()
                    is_last = after == goal and name == pipe["end_direction"]
                    shortest, longest = get_lengths(data, is_end=True)
                    if (
                        (is_last and number >= 3 and shortest <= length <= longest)
                        and new < best
                        and is_free(data, point, after, ignored | {pipe["end_box"]})
                    ):
                        best = new
                    shortest, longest = get_lengths(data, is_end=number == 1)
                    if not shortest <= length <= longest or new >= best:
                        continue
                    if new < following.get((after, name), float("inf")) and is_free(
                        data, point, after, ignored
                    ):
                        following[after, name] = new
        costs = following
    return best


def check(data: Data, reference: Proven | Published):
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1 + 1e-6
    assert reference.matches(model.objective_value)
    points = get_points(model)
    assert compute_cost(data, points) == round(model.objective_value)


def make_data(
    obstacles: list[tuple], zones: list[tuple], start_gap: int = 0, **changes
) -> Data:
    corners = ["x", "y", "z", "x2", "y2", "z2"]
    pipe = {
        "diameter": 2,
        "start_x": 1,
        "start_y": 1,
        "start_z": 1,
        "end_x": 7,
        "end_y": 5,
        "end_z": 2,
        "start_direction": "+x",
        "end_direction": "+x",
        "start_box": 1,
        "end_box": 2,
        "shortest": 1,
        "shortest_end": 1,
        "longest_end": 3,
        "unit_cost": 2,
        "bend_cost": 5,
    }
    boxes = [(0, 0, 0, 1, 2, 2, start_gap), (7, 4, 1, 8, 6, 3, 0), *obstacles]
    index = range(1, len(boxes) + 1)
    return Data(
        pd.DataFrame(boxes, columns=[*corners, "gap"], index=index),
        pd.DataFrame(
            zones, columns=[*corners, "cost"], index=range(101, 101 + len(zones))
        ),
        pd.Series(pipe | changes),
        {"x": (0, 8), "y": (0, 6), "z": (0, 5)},
    )


EVERYWHERE = (0, 0, 0, 8, 6, 5, 4)


@pytest.mark.parametrize(
    "data",
    [
        make_data([], [EVERYWHERE]),
        # A wall with a hole at the top, and another distance
        make_data([(4, 0, 0, 5, 6, 2, 0)], [EVERYWHERE]),
        make_data([(4, 0, 0, 4, 6, 1, 1)], [EVERYWHERE]),
        # Supports are cheaper in one zone, and the bottom of the pipe counts.
        make_data([], [EVERYWHERE, (0, 0, 2, 8, 6, 2, 1)]),
        make_data(
            [(3, 2, 0, 5, 4, 5, 0)], [(0, 0, 0, 4, 6, 2, 4), (4, 0, 2, 8, 6, 5, 1)]
        ),
        # Long legs only, and the end from above
        make_data([], [EVERYWHERE], shortest=2),
        make_data([], [EVERYWHERE], shortest_end=3),
        make_data([], [EVERYWHERE], end_direction="-z", longest_end=2),
        # The first leg has to be longer than the distance to the end.
        make_data(
            [], [EVERYWHERE], end_x=3, end_z=1, end_direction="-z", shortest_end=3
        ),
        # The end is straight ahead, but both end legs are too short to reach it.
        make_data([], [EVERYWHERE], end_y=1, end_z=1, longest_end=2),
        # The last leg is too short for all of the x-axis.
        make_data([], [EVERYWHERE], longest_end=1),
        # Two legs would be enough, but a pipe has at least three.
        make_data([], [EVERYWHERE], end_z=1, end_direction="+y", longest_end=6),
    ],
)
def test_all_ways(data: Data):
    check(data, Proven(find_best(data), "all ways on the grid", integer=True))


@pytest.mark.parametrize(
    "data",
    [
        # The pipe needs more space between the wall and its end.
        make_data([(4, 0, 0, 5, 6, 1, 1)], [EVERYWHERE]),
        # The first leg can touch the box at the start, but the second one can't.
        make_data([], [EVERYWHERE], start_gap=1, longest_end=1),
    ],
)
def test_no_way(data: Data):
    assert find_best(data) == float("inf")
    model = build_model(data)
    solve(model)
    assert model.status == gp.ModelStatus.IntegerInfeasible


@pytest.mark.full_license
@pytest.mark.parametrize(
    ("number", "cost"), [("3", 74982), ("8", 125055), ("20", 29948), ("27", 8124)]
)
def test_instances(number: str, cost: int):
    check(load(number), Published(cost, "MIPLIB 2017", integer=True))


def test_ends():
    # Each pipe connects two modules, so its ends are on them.
    for number in range(1, 28):
        data = load(str(number))
        for end in ("start", "end"):
            box = data.obstacles.loc[data.pipe[f"{end}_box"]]
            for axis in "xyz":
                assert box[axis] <= data.pipe[f"{end}_{axis}"] <= box[f"{axis}2"]
            # The pipe leaves or enters on this side. Pipe 24 starts one unit inside.
            sign, axis = data.pipe[f"{end}_direction"]
            side = box[f"{axis}2"] if (sign == "+") == (end == "start") else box[axis]
            assert abs(data.pipe[f"{end}_{axis}"] - side) <= (number == 24)


def test_data():
    data = load("3")
    assert len(data.obstacles) == 16 + 62
    assert len(data.zones) == 9 + 5 + 1
    assert data.obstacles.loc[4].tolist() == [125, 37, 0, 153, 65, 167, 1]
    assert data.pipe["unit_cost"] == 201
    assert data.pipe["bend_cost"] == 2001
    assert set(data.zones["cost"]) == {1, 51}
    assert len(load("27").obstacles) == 16 + 165
