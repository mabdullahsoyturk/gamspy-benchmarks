"""Read the OR-Library files for boxes on shelves into DataFrames.

A name such as baytp1-64 stands for the bays in the file baytp1 and the products of
family 64.
"""

import math
from dataclasses import dataclass, replace
from itertools import permutations
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    """All sizes are in millimeters."""

    # bay, width, height, depth, available_height: only as many bays as could be needed.
    # Boxes can be higher than the bay, up to the available height.
    bays: pd.DataFrame
    shelves: pd.DataFrame  # shelf, position: the possible shelves, from low to high
    products: pd.DataFrame  # product, quantity, length, width, height
    # option, product, depth, width, height: ways to stack all boxes of a product on a
    # shelf with this depth
    options: pd.DataFrame
    # The next shelf has to be this much higher than the boxes below it. This is the
    # thickness of a shelf and the gap that has to stay free below it.
    space_between: int
    side_gaps: int  # the gaps to the left and right side of the bay together
    product_gap: int  # gap between two products


def load(name: str) -> Data:
    """Load a problem by name, such as baytp1-64."""
    file, _, family = name.partition("-")
    products = pd.DataFrame(
        _read("products"), columns=["family", "quantity", "length", "width", "height"]
    )
    families = products["family"].astype(str)
    if file not in ("baytp1", "baytp2") or family not in set(families):
        raise ValueError(f"Unknown problem {name}. Use a name such as baytp1-64")
    products = products[families == family].drop(columns="family")
    products.insert(0, "product", range(1, len(products) + 1))

    bays = pd.DataFrame(
        _read(file), columns=["width", "height", "depth", "available_height"]
    )
    bays.insert(0, "bay", range(1, len(bays) + 1))
    columns = ["shelf", "thickness", "position", "top", "left", "between", "right"]
    shelves = pd.DataFrame(_read("shelves"), columns=columns)
    gaps = shelves[["thickness", "top", "left", "between", "right"]].drop_duplicates()
    if len(gaps) != 1:
        raise ValueError("Shelves with different gaps are not supported")
    [(thickness, top, left, between, right)] = gaps.itertuples(index=False, name=None)
    return make_data(
        bays,
        shelves[["shelf", "position"]],
        products,
        space_between=thickness + top,
        side_gaps=left + right,
        product_gap=between,
    )


def make_data(
    bays: pd.DataFrame,
    shelves: pd.DataFrame,
    products: pd.DataFrame,
    space_between: int,
    side_gaps: int,
    product_gap: int,
) -> Data:
    """List the ways to stack each product, and leave out bays that aren't needed."""
    rows = [
        (product.product, depth, width, height)
        for product in products.itertuples()
        for depth in sorted(set(bays["depth"]))
        for width, height in _find_options(product, depth)
    ]
    options = pd.DataFrame(rows, columns=["product", "depth", "width", "height"])
    options.insert(0, "option", range(1, len(options) + 1))
    data = Data(bays, shelves, products, options, space_between, side_gaps, product_gap)
    return replace(data, bays=bays.head(count_bays(data)))


def _find_options(product, depth: int) -> list[tuple[int, int]]:
    """Return the width and height of each useful way to stack a product.

    All boxes are turned the same way. A lower stack is only useful if it is wider.
    """
    found = set()
    sizes = (product.length, product.width, product.height)
    for width, box_depth, height in permutations(sizes):
        behind = depth // box_depth  # boxes behind each other
        if behind == 0:
            continue
        for layers in range(1, product.quantity + 1):
            columns = math.ceil(product.quantity / (behind * layers))
            found.add((columns * width, layers * height))
    useful = []
    for width, height in sorted(found, key=lambda option: (option[1], option[0])):
        if not useful or width < useful[-1][0]:
            useful.append((width, height))
    return useful


def count_bays(data: Data) -> int:
    """Return a number of bays that is certainly enough, by filling shelf after shelf.

    The first product on a shelf is the one that needs the most height. It is stacked as
    low as possible. The others are stacked as narrow as possible below that height.
    """
    left = set(data.products["product"])
    for bay in data.bays.itertuples():
        room = bay.width - data.side_gaps
        stacks = {product: [] for product in left}  # from low to high
        for option in data.options.itertuples():
            fits = option.depth == bay.depth and option.width <= room
            if fits and option.product in left:
                stacks[option.product].append((option.height, option.width))

        lowest_position = 0
        for position in data.shelves["position"]:
            if position < lowest_position or position > bay.height:
                continue
            free = bay.available_height - position
            lowest = {
                product: stacks[product][0][0]
                for product in left
                if stacks[product] and stacks[product][0][0] <= free
            }
            if not lowest:
                break
            height = max(lowest.values())
            used = 0
            for product in sorted(lowest, key=lowest.get, reverse=True):
                width = min(w for h, w in stacks[product] if h <= height)
                if used + width <= room:
                    used += width + data.product_gap
                    left.remove(product)
            lowest_position = position + height + data.space_between
        if not left:
            return bay.bay
    raise ValueError("The simple rule can't store all products in the bays")


def _read(file: str) -> list[list[int]]:
    lines = instances.locate(HERE, file).read_text().splitlines()
    return [[int(word) for word in line.split()] for line in lines if line.strip()]


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for file in ("baytp1", "baytp2"):
        for family in sorted({row[0] for row in _read("products")}):
            data = load(f"{file}-{family}")
            sizes = len(data.products), len(data.options), len(data.bays)
            print(f"{file}-{family}", *sizes)
