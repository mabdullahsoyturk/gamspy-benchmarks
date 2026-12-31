import math
from collections import Counter
from itertools import pairwise, product

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Bounded
from or_library.container_loading_with_weights.data_loader import (
    HERE,
    Box,
    Data,
    load,
    load_file,
    make_data,
)
from or_library.container_loading_with_weights.gamspy_model import (
    build_model,
    get_places,
)

# The best loading of wtpack1-44 that we know, and the highest possible stack at one
# point: two boxes of 25 cm below one of 36 cm. The README explains this.
RANGE = Bounded(10_422_334 / (587 * 233 * 220), 86 / 220, "our own bounds")

# shape, x, y, z
type Place = tuple[int, int, int, int]


def is_valid(data: Data, places: list[Place]) -> bool:
    """Check the positions, the loads and the number of boxes without GAMSPy."""
    shapes = {shape.shape: shape for shape in data.shapes.itertuples()}
    boxes = [(shapes[shape], x, y, z) for shape, x, y, z in places]
    for box, x, y, z in boxes:
        ends = (x + box.length, y + box.width, z + box.height)
        if any(end > limit for end, limit in zip(ends, data.container, strict=True)):
            return False
    used = Counter(box.type for box, *_ in boxes)
    counts = dict(data.boxes.itertuples(index=False, name=None))
    if any(count > counts[box_type] for box_type, count in used.items()):
        return False

    # It is enough to check the points where a box starts along x and a box along y. If
    # some boxes have a point in common, they also have one of these in common.
    for u, v in product({x for _, x, _, _ in boxes}, {y for _, _, y, _ in boxes}):
        stack = sorted(
            (z, box)
            for box, x, y, z in boxes
            if x <= u < x + box.length and y <= v < y + box.width
        )
        if any(z + box.height > above for (z, box), (above, _) in pairwise(stack)):
            return False
        load_above = 0
        for _, box in reversed(stack):
            if load_above > box.strength + 1e-6:
                return False
            load_above += box.pressure
    return True


def find_volume(data: Data, places: list[Place]) -> int:
    volumes = data.shapes[["length", "width", "height"]].prod(axis=1)
    volume_of = dict(zip(data.shapes["shape"], volumes, strict=True))
    return sum(volume_of[shape] for shape, *_ in places)


def find_best(data: Data, step: int) -> int:
    """Return the largest volume, by trying all positions at multiples of the step."""
    types = dict(zip(data.shapes["shape"], data.shapes["type"], strict=True))
    options = {number: [] for number in data.boxes["type"]}
    for shape, box_type in types.items():
        for start in product(*(range(0, limit, step) for limit in data.container)):
            if is_valid(data, [(shape, *start)]):
                options[box_type].append((shape, *start))
    # One entry for each box, with its volume. The largest boxes come first.
    boxes = [
        (find_volume(data, options[box_type][:1]), box_type)
        for box_type, count in data.boxes.itertuples(index=False, name=None)
        for _ in range(count)
    ]
    boxes.sort(reverse=True)
    best = 0

    def add_boxes(places: list[Place], volume: int, box: int, first: int) -> None:
        nonlocal best
        best = max(best, volume)
        if volume + sum(size for size, _ in boxes[box:]) <= best:
            return
        size, box_type = boxes[box]
        # Boxes of one type are the same, so we only try them in one order.
        same_next = box + 1 < len(boxes) and boxes[box + 1][1] == box_type
        for index in range(first, len(options[box_type])):
            place = options[box_type][index]
            if is_valid(data, [*places, place]):
                following = index + 1 if same_next else 0
                add_boxes([*places, place], volume + size, box + 1, following)
        # Or leave out this box, and all others of the same type
        others = [
            n for n, (_, other) in enumerate(boxes) if n > box and other != box_type
        ]
        if others:
            add_boxes(places, volume, others[0], 0)

    add_boxes([], 0, 0, 0)
    return best


def test_parser():
    container, boxes = load_file("wtpack1")["44"]
    assert container == (587, 233, 220)
    assert [box.count for box in boxes] == [61, 44, 37]
    assert boxes[0].sizes == (114, 67, 25)
    assert boxes[0].can_be_vertical == (False, False, True)
    assert boxes[0].weight == 190.95
    assert boxes[0].strengths == (0.04336, 0.10356, 0.06762)


def test_shapes():
    data = load("wtpack1-44")
    # Only the height of these boxes can be vertical, so each type has two shapes.
    assert data.shapes["type"].tolist() == [1, 1, 2, 2, 3, 3]
    first = data.shapes.iloc[0]
    assert first[["length", "width", "height"]].tolist() == [67, 114, 25]
    assert first["pressure"] == pytest.approx(190.95 * 1000 / (67 * 114))
    assert first["strength"] == pytest.approx(67.62)
    # Only boxes of type 1 can carry others, and they are 25 cm high.
    assert data.z_points == list(range(0, 176, 25))


@pytest.mark.parametrize("name", ["wtpack1", "wtpack1-0", "wtpack1-101"])
def test_unknown_problem(name):
    with pytest.raises(ValueError, match="wtpack1-1 to wtpack1-100"):
        load(name)


def make_staircase() -> Data:
    """Make a problem where box 1 carries box 2, and box 2 carries box 3.

    Box 1 is too weak to carry both, so box 3 can't be above box 1.
    """
    only_height = (False, False, True)
    return make_data(
        (30, 10, 40),
        [
            Box((20, 10, 20), only_height, 1, 6, (0, 0, 0.01)),
            Box((30, 10, 10), only_height, 1, 3, (0, 0, 0.02)),
            Box((10, 10, 10), only_height, 1, 2, (0, 0, 0)),
        ],
    )


def make_strong_boxes() -> Data:
    """Make a problem with two strong boxes that don't fit next to each other."""
    only_height = (False, False, True)
    return make_data(
        (20, 10, 10),
        [
            Box((10, 10, 10), only_height, 1, 1, (0, 0, 0.03)),
            Box((20, 10, 10), only_height, 1, 2, (0, 0, 0.03)),
        ],
    )


@pytest.mark.parametrize(
    "data", [load("example-1"), make_staircase(), make_strong_boxes()]
)
def test_against_all_loadings(data):
    # All sizes are multiples of 10. If we round the positions down to multiples of 10,
    # no boxes overlap that didn't before, also when seen from above.
    best = find_best(data, step=10)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert model.objective_value == pytest.approx(best / math.prod(data.container))
    places = get_places(model)
    assert is_valid(data, places)
    assert find_volume(data, places) == best


def test_staircase():
    data = make_staircase()
    # All three boxes fit, if box 3 is next to box 1 when seen from above.
    assert is_valid(data, [(1, 0, 0, 0), (2, 0, 0, 20), (3, 20, 0, 30)])
    assert not is_valid(data, [(1, 0, 0, 0), (2, 0, 0, 20), (3, 0, 0, 30)])
    assert find_best(data, step=10) == 8000


@pytest.mark.full_license
def test_wtpack():
    # This problem is too hard to solve in a test. So we check the best loading that we
    # know, and that the model accepts it.
    data = load("wtpack1-44")
    loading = pd.read_csv(HERE / "data" / "wtpack1-44-loading.csv")
    loading = loading.merge(data.shapes, on=["length", "width", "height"])
    places = list(loading[["shape", "x", "y", "z"]].itertuples(index=False, name=None))
    assert is_valid(data, places)
    share = find_volume(data, places) / math.prod(data.container)
    assert share == pytest.approx(RANGE.lower)
    assert RANGE.matches(share)

    model = build_model(data)
    m = model.container
    loaded = gp.Set(m, "loaded", domain=m["fits"].domain, records=places)
    place, position = m["place"], m["fits"].domain
    place.fx[position] = 0
    place.fx[loaded] = 1
    model.solve()
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert model.objective_value == pytest.approx(share)
