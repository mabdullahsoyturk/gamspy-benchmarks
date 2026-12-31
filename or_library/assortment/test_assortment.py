from collections import defaultdict

import gamspy as gp
import pytest

from common.reference import Proven
from or_library.assortment.data_loader import load
from or_library.assortment.gamspy_model import build_model, get_stock

OWN_SOLVE = "solved to optimality with CPLEX"


def test_parser():
    data = load("assort1")
    assert (len(data.stock), len(data.pieces), data.waste_cost) == (10, 10, 1)
    assert data.stock.iloc[0].tolist() == [1, 80, 73, 0]
    assert data.pieces.iloc[0].tolist() == [1, 48, 48, 20, 38, 0]
    assert data.max_types == 2
    # Every plate and every cut is listed once.
    assert len(set(data.plates)) == len(data.plates)
    assert data.cuts["cut"].is_unique
    assert set(data.parts["plate"]) <= set(data.plates)
    assert set(data.first_plates["plate"]) <= set(data.plates)


@pytest.mark.parametrize(
    ("name", "best"),
    [
        ("assort10", 220101),
        pytest.param("assort1", 20738, marks=pytest.mark.full_license),
        pytest.param(
            "assort4", 16240, marks=[pytest.mark.full_license, pytest.mark.download]
        ),
        pytest.param(
            "assort8", 189833, marks=[pytest.mark.full_license, pytest.mark.download]
        ),
        pytest.param(
            "assort12", 278998, marks=[pytest.mark.full_license, pytest.mark.download]
        ),
    ],
)
def test_assortment(name, best):
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    assert model.status == gp.ModelStatus.OptimalGlobal
    assert Proven(best, OWN_SOLVE, integer=True).matches(model.objective_value)

    # Check the solution in plain Python.
    stock = get_stock(model)
    assert len(stock) <= data.max_types
    pieces = data.pieces.set_index("piece")
    take = model.container["take"].records
    taken = take.groupby("i", observed=True)["level"].sum()
    taken.index = taken.index.astype(int)
    assert (taken >= pieces["min"] - 1e-6).all()
    assert (taken <= pieces["max"] + 1e-6).all()

    # The wasted area is the area of the stock, minus the area of the pieces.
    sizes = data.stock.set_index("rectangle")
    stock_area = sum(
        sizes.loc[rectangle, "length"] * sizes.loc[rectangle, "width"] * count
        for rectangle, count in stock.items()
    )
    piece_area = (taken * pieces["length"] * pieces["width"]).sum()
    assert round(stock_area - piece_area) == round(model.objective_value)

    # No plate is used more often than it is available.
    left = defaultdict(float)
    first_plates = data.first_plates.set_index("rectangle")["plate"]
    for rectangle, count in stock.items():
        left[first_plates[rectangle]] += count
    cut = model.container["cut"].records.set_index("k")["level"]
    for row in data.cuts.itertuples():
        left[row.plate] -= cut[row.cut]
    for row in data.parts.itertuples():
        left[row.plate] += row.count * cut[row.cut]
    for row in take.itertuples():
        left[row.p] -= row.level
    assert min(left.values()) >= -1e-6
