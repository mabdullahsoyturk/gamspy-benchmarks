"""Read OR-Library assortment files into DataFrames."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import guillotine_cutting, instances
from common.guillotine_cutting import Instance

HERE = Path(__file__).parent

# The files don't contain these numbers. They are in table 1 of Beasley's paper.
MAX_TYPES = {
    f"assort{number}": 2 if number in (1, 2, 3, 7, 8, 9) else 3
    for number in range(1, 13)
}


@dataclass(frozen=True)
class Data:
    max_types: int  # how many types of stock rectangles can be used
    waste_cost: int  # cost of each unit of wasted area
    stock: pd.DataFrame  # rectangle, length, width, fixed_cost
    pieces: pd.DataFrame  # piece, length, width, min, max, value
    # The plates and cuts that a solution may need
    plates: list[str]
    first_plates: pd.DataFrame  # rectangle, plate: the plate that a rectangle starts as
    cuts: pd.DataFrame  # cut, plate
    parts: pd.DataFrame  # cut, plate, count
    fits: pd.DataFrame  # plate, piece


def load(name: str) -> Data:
    """Load an instance by name, such as assort1."""
    path = instances.locate(HERE, name)
    numbers = [int(word) for word in path.read_text().split()]
    m, n, waste_cost = numbers[:3]
    if len(numbers) != 3 + 3 * n + 5 * m:
        raise ValueError(f"{path.name} doesn't match its header")
    stock = _make_table(numbers[3 : 3 + 3 * n], ["length", "width", "fixed_cost"])
    pieces = _make_table(
        numbers[3 + 3 * n :], ["length", "width", "min", "max", "value"]
    )
    stock.insert(0, "rectangle", range(1, n + 1))
    pieces.insert(0, "piece", range(1, m + 1))

    # Different stock rectangles can give the same plates. These need to be listed once.
    plates: list[str] = []
    first_plates, cuts, parts, fits = [], [], [], []
    for rectangle in stock.itertuples():
        size = (rectangle.length, rectangle.width)
        found = guillotine_cutting.find_cuts(Instance(stock=size, pieces=pieces))
        first_plates.append((rectangle.rectangle, found.stock))
        new = [plate for plate in found.plates if plate not in plates]
        new_cuts = found.cuts[found.cuts["plate"].isin(new)]
        new_parts = found.parts[found.parts["cut"].isin(new_cuts["cut"])]
        plates += new
        # Give the cuts names that differ between stock rectangles.
        prefix = f"{rectangle.rectangle}-"
        cuts.append(new_cuts.assign(cut=prefix + new_cuts["cut"].astype(str)))
        parts.append(new_parts.assign(cut=prefix + new_parts["cut"].astype(str)))
        fits.append(found.fits[found.fits["plate"].isin(new)])

    return Data(
        max_types=MAX_TYPES[name],
        waste_cost=waste_cost,
        stock=stock,
        pieces=pieces,
        plates=plates,
        first_plates=pd.DataFrame(first_plates, columns=["rectangle", "plate"]),
        cuts=pd.concat(cuts),
        parts=pd.concat(parts),
        fits=pd.concat(fits),
    )


def _make_table(numbers: list[int], columns: list[str]) -> pd.DataFrame:
    size = len(columns)
    rows = [numbers[start : start + size] for start in range(0, len(numbers), size)]
    return pd.DataFrame(rows, columns=columns)


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, len(data.stock), len(data.pieces), len(data.plates), len(data.cuts))
