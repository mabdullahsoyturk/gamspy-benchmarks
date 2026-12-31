from collections import Counter
from itertools import combinations

import gamspy as gp
import pytest

from common.reference import Proven, Published
from or_library.constrained_non_guillotine_cutting.data_loader import load, load_file
from or_library.constrained_non_guillotine_cutting.gamspy_model import (
    build_model,
    get_places,
)

REPORT = "Alvarez-Valdes et al., https://www.uv.es/sestio/TechRep/tr01-04.pdf"
OWN_SOLVE = "solved to optimality with CPLEX"


def solve(name):
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    return data, model


def test_parser():
    assert len(load_file("ngcutap")) == 21
    data = load("ngcutap-1")
    assert (data.length, data.width, len(data.pieces)) == (10, 10, 5)
    assert data.pieces.iloc[0].tolist() == [1, 3, 7, 0, 2, 35]
    # Lengths 3, 8, 10, 5 and 2, with at most 2, 2, 1, 3 and 2 pieces
    assert data.x_positions == [0, 2, 3, 4, 5, 6, 7, 8, 9]


@pytest.mark.parametrize("name", ["ngcutap", "ngcutap-0", "ngcutap-22"])
def test_unknown_problem(name):
    with pytest.raises(ValueError, match="ngcutap-1 to ngcutap-21"):
        load(name)


@pytest.mark.parametrize(
    ("name", "reference"),
    [
        *(
            (f"ngcutap-{number}", Published(best, REPORT, integer=True))
            for number, best in [
                (1, 164),
                (2, 230),
                (3, 247),
                (4, 268),
                (5, 358),
                (6, 289),
                (7, 430),
                (8, 834),
                (9, 924),
                (10, 1452),
                (11, 1688),
                (13, 1178),
            ]
        ),
        pytest.param(
            "ngcutap-14",
            Published(1270, REPORT, integer=True),
            marks=pytest.mark.full_license,
        ),
        pytest.param(
            "ngcutcon-2",
            Proven(225, OWN_SOLVE, integer=True),
            marks=pytest.mark.download,
        ),
    ],
)
def test_constrained_non_guillotine_cutting(name, reference):
    data, model = solve(name)
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert reference.matches(model.objective_value)

    places = get_places(model)
    pieces = data.pieces.set_index("piece")
    assert reference.matches(sum(pieces["value"][piece] for piece, _, _ in places))
    counts = Counter(piece for piece, _, _ in places)
    assert all(
        row.min <= counts[row.piece] <= row.max
        for row in data.pieces.itertuples(index=False)
    )

    rectangles = [
        (x, x + pieces["length"][piece], y, y + pieces["width"][piece])
        for piece, x, y in places
    ]
    assert all(
        right <= data.length and top <= data.width for _, right, _, top in rectangles
    )
    for a, b in combinations(rectangles, 2):
        assert a[1] <= b[0] or b[1] <= a[0] or a[3] <= b[2] or b[3] <= a[2]


@pytest.mark.download
def test_infeasible_problem():
    # The minimum numbers of pieces don't fit on the plate.
    _, model = solve("ngcutcon-10")
    assert model.status == gp.ModelStatus.IntegerInfeasible
