from collections import Counter

import gamspy as gp
import pytest

from common.reference import Proven, Published
from or_library.one_dimensional_bin_packing.data_loader import (
    find_places,
    load,
    load_file,
)
from or_library.one_dimensional_bin_packing.gamspy_model import build_model, get_bins

OR_LIBRARY = "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/binpackinfo.html"
OWN_SOLVE = "solved to optimality with CPLEX"


def test_parser():
    problems = load_file("binpack1")
    assert list(problems) == [f"u120_{number:02}" for number in range(20)]
    data = problems["u120_00"]
    assert data.capacity == 1500  # sizes are multiplied by 10
    assert data.items["count"].sum() == 120
    assert data.items["size"].max() == 980


def test_places():
    # Two items of size 3 and one of size 2 in a bin of size 7
    places = find_places(7, {3: 2, 2: 1})
    assert places == [(0, 2, 2), (0, 3, 3), (3, 2, 5), (3, 3, 6)]


@pytest.mark.parametrize("name", ["binpack1", "binpack1-1", "binpack1-t60_00"])
def test_unknown_problem(name):
    with pytest.raises(ValueError, match="u120_00"):
        load(name)


@pytest.mark.parametrize(
    ("name", "reference"),
    [
        ("binpack1-u120_11", Published(49, OR_LIBRARY, integer=True)),
        pytest.param(
            "binpack1-u120_00",
            Published(48, OR_LIBRARY, integer=True),
            marks=pytest.mark.full_license,
        ),
        pytest.param(
            "binpack1-u120_08",
            Proven(50, OWN_SOLVE, integer=True),
            marks=pytest.mark.full_license,
        ),
        *(
            pytest.param(
                name,
                Published(best, OR_LIBRARY, integer=True),
                marks=[pytest.mark.download, pytest.mark.full_license],
            )
            for name, best in [
                ("binpack4-u1000_00", 399),
                ("binpack5-t60_00", 20),
                ("binpack8-t501_00", 167),
            ]
        ),
    ],
)
def test_one_dimensional_bin_packing(name, reference):
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert reference.matches(model.objective_value)

    bins = get_bins(model)
    assert reference.matches(len(bins))
    assert all(sum(sizes) <= data.capacity for sizes in bins)
    packed = Counter(size for sizes in bins for size in sizes)
    assert packed == data.items.set_index("size")["count"].to_dict()
