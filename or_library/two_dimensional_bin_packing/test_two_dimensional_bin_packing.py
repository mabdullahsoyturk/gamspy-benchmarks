from collections import Counter
from itertools import combinations

import gamspy as gp
import pytest

from common.reference import Proven
from or_library.two_dimensional_bin_packing.data_loader import (
    Data,
    count_bins,
    find_positions,
    load,
    load_file,
    make_data,
)
from or_library.two_dimensional_bin_packing.gamspy_model import build_model, get_places

OWN_SOLVE = "solved to optimality with CPLEX"


def solve(data: Data) -> gp.Model:
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    return model


def check_packing(data: Data, model: gp.Model) -> int:
    """Check the packing in plain Python, and return the number of bins."""
    places = get_places(model)
    items = data.items.set_index("item")
    bins = data.bins.set_index("bin")
    packed = Counter(item for _, item, _, _ in places)
    assert packed == dict(items["count"])

    content: dict[int, list[tuple[int, int, int, int]]] = {}
    for number, item, x, y in places:
        right, top = x + items["width"][item], y + items["height"][item]
        assert right <= bins["width"][number]
        assert top <= bins["height"][number]
        content.setdefault(number, []).append((x, right, y, top))
    for rectangles in content.values():
        for a, b in combinations(rectangles, 2):
            assert a[1] <= b[0] or b[1] <= a[0] or a[3] <= b[2] or b[3] <= a[2]

    area = sum(bins["width"][number] * bins["height"][number] for number in content)
    assert area == round(model.objective_value)
    return len(content)


def test_parser():
    problems = load_file("binpacktwo")
    assert len(problems) == 43
    bins, items = problems["ngcut1"]
    assert bins == [(10, 10)] * 3
    assert len(items) == 10
    assert items[0] == (3, 7)

    bins, items = problems["M1a"]
    assert len(bins) == 16
    assert bins[:3] == [(20, 20), (20, 20), (10, 30)]
    # The spreadsheet lists this total area.
    assert sum(width * height for width, height in items) == 2520


def test_positions():
    assert find_positions([3, 3, 5], limit=10) == [0, 3, 5, 6, 8]


def test_count_bins():
    # Two rows of two items fit in a bin.
    assert count_bins((4, 4), [(2, 2)] * 4) == 1
    assert count_bins((4, 4), [(2, 2)] * 5) == 2


@pytest.mark.parametrize("name", ["binpacktwo", "binpacktwo-ngcut0"])
def test_unknown_problem(name):
    with pytest.raises(ValueError, match="ngcut1, ngcut2"):
        load(name)


def test_bins_of_different_sizes():
    # The two smaller bins together are the cheapest choice.
    data = make_data(bins=[(5, 5), (4, 2), (3, 3)], items=[(4, 2), (3, 3)])
    model = solve(data)
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert Proven(17, "4 x 2 + 3 x 3", integer=True).matches(model.objective_value)
    assert check_packing(data, model) == 2


@pytest.mark.parametrize(
    ("problem", "area", "bins"),
    [
        ("ngcut1", 300, 3),
        ("ngcut2", 400, 4),
        ("ngcut3", 300, 3),
        ("ngcut4", 300, 2),
        ("ngcut5", 450, 3),
        ("ngcut6", 450, 3),
        ("ngcut7", 400, 1),
        ("ngcut8", 800, 2),
        ("ngcut10", 2700, 3),
        ("cgcut1", 300, 2),
        *(
            pytest.param(problem, area, bins, marks=pytest.mark.full_license)
            for problem, area, bins in [
                ("ngcut9", 1200, 3),
                ("ngcut11", 1800, 2),
                ("gcut1", 312500, 5),
            ]
        ),
    ],
)
def test_two_dimensional_bin_packing(problem, area, bins):
    data = load(f"binpacktwo-{problem}")
    model = solve(data)
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert Proven(area, OWN_SOLVE, integer=True).matches(model.objective_value)
    assert check_packing(data, model) == bins
