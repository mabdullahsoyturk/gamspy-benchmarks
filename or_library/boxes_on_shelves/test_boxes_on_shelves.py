import math
from itertools import permutations

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Proven
from or_library.boxes_on_shelves.data_loader import Data, load, make_data
from or_library.boxes_on_shelves.gamspy_model import build_model, get_storage

OWN_SOLVE = "solved to optimality with CPLEX"


def find_width(product, height: int, depth: int) -> float:
    """Return the smallest width for all boxes of a product, below a given height."""
    widths = [math.inf]
    for width, box_depth, box_height in permutations(
        (product.length, product.width, product.height)
    ):
        in_column = (depth // box_depth) * (height // box_height)
        if in_column:
            widths.append(math.ceil(product.quantity / in_column) * width)
    return min(widths)


def find_fewest_bays(data: Data) -> int:
    """Find the smallest number of bays without GAMSPy, by trying all sets of products.

    A set of products is a number: its bits say which products are in the set.
    """
    products = list(data.products.itertuples())
    everything = 2 ** len(products) - 1
    positions = data.shelves["position"].tolist()
    heights = sorted(set(data.options["height"]))

    def list_parts(products_left: int):
        """List all sets that are part of a set, without the empty one."""
        part = products_left
        while part:
            yield part
            part = (part - 1) & products_left

    def find_bay_sets(bay) -> set[int]:
        """List all sets of products that fit in a bay."""
        # The lowest height at which each set fits on a single shelf
        lowest = {}
        for height in heights:
            widths = [find_width(item, height, bay.depth) for item in products]
            for items in range(1, everything + 1):
                if items not in lowest:
                    chosen = [w for i, w in enumerate(widths) if items >> i & 1]
                    gaps = data.side_gaps + data.product_gap * (len(chosen) - 1)
                    if sum(chosen) + gaps <= bay.width:
                        lowest[items] = height
        # The lowest shelf that can be put up above each set
        next_position = {0: positions[0]}
        fitting = set()
        for items in range(1, everything + 1):
            for part in list_parts(items):
                below = next_position.get(items - part)
                if part not in lowest or below is None or below > bay.height:
                    continue
                top = below + lowest[part]
                if top <= bay.available_height:
                    fitting.add(items)
                higher = [p for p in positions if p >= top + data.space_between]
                if higher:
                    found = min(higher[0], next_position.get(items, math.inf))
                    next_position[items] = found
        return fitting

    stored = {0}
    cache = {}
    for bay in data.bays.itertuples():
        size = (bay.width, bay.height, bay.depth, bay.available_height)
        if size not in cache:
            cache[size] = find_bay_sets(bay)
        stored |= {a | b for a in stored for b in cache[size]}
        if everything in stored:
            return bay.bay
    raise AssertionError("The products don't fit")


def check_storage(model: gp.Model, data: Data) -> int:
    """Check the stored products without GAMSPy, and return the number of used bays."""
    storage = get_storage(model, data)
    assert sorted(storage["product"]) == data.products["product"].tolist()
    products = {product.product: product for product in data.products.itertuples()}
    bays = {bay.bay: bay for bay in data.bays.itertuples()}
    for number, stored in storage.groupby("bay"):
        bay = bays[number]
        positions = sorted(set(stored["position"]))
        assert set(positions) <= set(data.shelves["position"])
        assert positions[-1] <= bay.height
        for position, following in zip(positions, [*positions[1:], None], strict=True):
            limit = bay.available_height
            if following is not None:
                limit = following - data.space_between
            on_shelf = stored[stored["position"] == position]
            for item in on_shelf.itertuples():
                assert position + item.height <= limit
                width = find_width(products[item.product], item.height, bay.depth)
                assert width == item.width
            gaps = data.side_gaps + data.product_gap * (len(on_shelf) - 1)
            assert on_shelf["width"].sum() + gaps <= bay.width
    # Bays are used in order, so all bays before the last one count too.
    return storage["bay"].max()


def solve(data: Data) -> gp.Model:
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model


def test_parser():
    data = load("baytp1-63")
    assert data.products.iloc[0].to_dict() == {
        "product": 1,
        "quantity": 3,
        "length": 769,
        "width": 443,
        "height": 144,
    }
    assert data.bays.iloc[0].to_dict() == {
        "bay": 1,
        "width": 1200,
        "height": 2400,
        "depth": 650,
        "available_height": 3000,
    }
    assert data.shelves["position"].tolist() == list(range(0, 2401, 50))
    assert (data.space_between, data.side_gaps, data.product_gap) == (55, 20, 10)


def test_exact_fit():
    # Two products fill the width of each shelf, and two shelves fill the height. So all
    # products fit in the first bay, but only without any space left.
    bays = [(1, 120, 50, 10, 100), (2, 120, 50, 10, 100)]
    boxes = [(40, 40), (50, 40), (40, 50), (50, 50)]
    data = make_data(
        pd.DataFrame(
            bays, columns=["bay", "width", "height", "depth", "available_height"]
        ),
        pd.DataFrame({"shelf": [1, 2], "position": [0, 50]}),
        pd.DataFrame(
            [(i, 1, width, 10, height) for i, (width, height) in enumerate(boxes, 1)],
            columns=["product", "quantity", "length", "width", "height"],
        ),
        space_between=10,
        side_gaps=20,
        product_gap=10,
    )
    model = solve(data)
    assert find_fewest_bays(data) == check_storage(model, data) == 1


def test_options():
    # Three boxes of 769 x 443 x 144 mm, in a bay that is 650 mm deep. The first option
    # is one layer. The others are stacks of boxes that are turned in some way.
    data = load("baytp1-63")
    options = data.options[data.options["product"] == 1]
    assert options[["width", "height"]].iloc[0].tolist() == [769 * 3, 144]
    assert (options["height"].diff().dropna() > 0).all()
    assert (options["width"].diff().dropna() < 0).all()
    for option in options.itertuples():
        product = next(data.products.itertuples())
        assert find_width(product, option.height, option.depth) == option.width


@pytest.mark.parametrize("name", ["baytp1", "baytp1-0", "baytp3-1", "baytp1-x"])
def test_unknown_problem(name):
    with pytest.raises(ValueError, match="baytp1-64"):
        load(name)


@pytest.mark.parametrize(
    "name",
    [
        "baytp1-63",
        "baytp1-42",
        "baytp1-48",
        "baytp2-48",
        pytest.param("baytp1-26", marks=pytest.mark.full_license),
        pytest.param("baytp2-26", marks=pytest.mark.full_license),
        pytest.param("baytp2-42", marks=pytest.mark.full_license),
    ],
)
def test_against_all_sets(name):
    data = load(name)
    model = solve(data)
    assert model.objective_value == pytest.approx(find_fewest_bays(data))
    assert check_storage(model, data) == round(model.objective_value)


@pytest.mark.full_license
@pytest.mark.parametrize(("name", "bays"), [("baytp1-34", 2), ("baytp1-64", 3)])
def test_boxes_on_shelves(name, bays):
    data = load(name)
    model = solve(data)
    reference = Proven(bays, OWN_SOLVE, integer=True)
    assert reference.matches(model.objective_value)
    assert reference.matches(check_storage(model, data))
