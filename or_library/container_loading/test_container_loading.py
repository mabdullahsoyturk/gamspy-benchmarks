import math
from collections import Counter
from itertools import combinations

import gamspy as gp
import pytest

from common.reference import Published
from or_library.container_loading.data_loader import (
    Data,
    find_positions,
    load,
    load_file,
    make_data,
)
from or_library.container_loading.gamspy_model import build_model, get_places

KURPEL = (
    "Kurpel et al. (2020), Table 4, "
    "https://www.cirrelt.ca/documentstravail/cirrelt-2018-26.pdf"
)
ANY_SIDE = (True, True, True)


def solve(data: Data) -> gp.Model:
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model


def check_loading(model: gp.Model, data: Data, boxes: list) -> tuple[int, float]:
    """Check the solution against the data, without GAMSPy.

    `boxes` has the sizes, the sides that can be vertical and the number of boxes for
    each type. Return the number of containers and the filled share of one container.
    """
    shapes = {row[0]: row[1:] for row in data.shapes.itertuples(index=False)}
    containers = {}
    loaded = Counter()
    volume = 0
    for container, shape, *start in get_places(model):
        box_type, *sizes = shapes[shape]
        original, can_be_vertical, _ = boxes[box_type - 1]
        assert sorted(sizes) == sorted(original)
        height = sizes[2]
        assert any(
            up and side == height
            for side, up in zip(original, can_be_vertical, strict=True)
        )
        end = [a + size for a, size in zip(start, sizes, strict=True)]
        assert all(b <= limit for b, limit in zip(end, data.container, strict=True))
        containers.setdefault(container, []).append((start, end))
        loaded[box_type] += 1
        volume += math.prod(sizes)

    for placed in containers.values():
        for (start, end), (other_start, other_end) in combinations(placed, 2):
            assert any(
                end[axis] <= other_start[axis] or other_end[axis] <= start[axis]
                for axis in range(3)
            )
    for box_type, (_, _, count) in enumerate(boxes, start=1):
        if data.load_all:
            assert loaded[box_type] == count
        else:
            assert loaded[box_type] <= count
    return len(containers), volume / math.prod(data.container)


def test_parser():
    problems = load_file("thpack9")
    assert list(problems) == [str(number) for number in range(1, 48)]
    data = problems["10"]
    assert data.container == (40, 36, 52)
    assert data.boxes["count"].tolist() == [50, 60]


@pytest.mark.parametrize("number", ["18", "19", "20"])
def test_line_with_a_missing_number(number):
    data = load(f"thpack9-{number}")
    assert data.boxes["count"].tolist() == [15, 12, 20]
    assert len(data.shapes) == 3 * 6  # each box can be turned in six ways


@pytest.mark.download
def test_parser_with_seeds():
    data = load("thpack1-1")
    assert data.container == (587, 233, 220)
    assert not data.load_all
    assert data.boxes["count"].tolist() == [40, 33, 39]
    # Only the shortest side of the first box can be vertical.
    heights = data.shapes.query("type == 1")["height"]
    assert set(heights) == {30}


def test_box_that_does_not_fit():
    with pytest.raises(ValueError, match="type 2"):
        boxes = [((1, 1, 1), ANY_SIDE, 1), ((3, 1, 1), ANY_SIDE, 1)]
        make_data((2, 2, 2), boxes, load_all=True)


@pytest.mark.parametrize("name", ["thpack9", "thpack9-48"])
def test_unknown_problem(name):
    with pytest.raises(ValueError, match="thpack9-1 to thpack9-47"):
        load(name)


def test_positions():
    # Two boxes of size 3 and one of size 4, along an axis of length 10
    assert find_positions(10, [([3], 2), ([4], 1)]) == [0, 3, 4, 6, 7]


@pytest.mark.parametrize(
    ("name", "containers"),
    [
        ("thpack9-10", 55),
        pytest.param("thpack9-6", 10, marks=pytest.mark.full_license),
        pytest.param("thpack9-7", 16, marks=pytest.mark.full_license),
        pytest.param("thpack9-8", 4, marks=pytest.mark.full_license),
        pytest.param("thpack9-13", 25, marks=pytest.mark.full_license),
        pytest.param("thpack9-36", 14, marks=pytest.mark.full_license),
    ],
)
def test_several_containers(name, containers):
    data = load(name)
    model = solve(data)
    reference = Published(containers, KURPEL, integer=True)
    assert reference.matches(model.objective_value)
    # In thpack9, every side of a box can be vertical.
    boxes = [
        (tuple(group.iloc[0][["length", "width", "height"]]), ANY_SIDE, count)
        for (_, group), count in zip(
            data.shapes.groupby("type"), data.boxes["count"], strict=True
        )
    ]
    used, _ = check_loading(model, data, boxes)
    assert reference.matches(used)


@pytest.mark.parametrize(
    ("boxes", "filled"),
    [
        # Two boxes lie on top of each other, and the third one stands next to them.
        ([((4, 2, 1), ANY_SIDE, 3)], 1),
        # Now the boxes can't stand, so there is only space for two of them.
        ([((4, 2, 1), (False, False, True), 3)], 2 / 3),
        # Two of the large cubes fit, and all of the small ones.
        ([((2, 2, 2), ANY_SIDE, 5), ((1, 1, 1), ANY_SIDE, 7)], 23 / 24),
    ],
)
def test_one_container(boxes, filled):
    data = make_data((4, 3, 2), boxes, load_all=False)
    model = solve(data)
    assert model.objective_value == pytest.approx(filled)
    assert check_loading(model, data, boxes) == (1, pytest.approx(filled))
