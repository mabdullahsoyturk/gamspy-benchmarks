"""Read OR-Library guillotine cutting files and find the cuts that a solution may need.

A guillotine cut goes through a whole plate in a straight line and gives two smaller
plates. The constrained and the unconstrained problem use the same model.
"""

from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

type Plate = tuple[int, int]  # length, width


@dataclass(frozen=True)
class Instance:
    stock: Plate
    pieces: pd.DataFrame  # piece, length, width, value, and limit in some files


@dataclass(frozen=True)
class Cuts:
    stock: str  # name of the first plate, such as "15x10"
    plates: list[str]
    cuts: pd.DataFrame  # cut, plate: the plate that is cut in two
    parts: pd.DataFrame  # cut, plate, count: the plates that the cut gives
    fits: pd.DataFrame  # plate, piece: the piece fits on the plate


def read(path: Path) -> Instance:
    numbers = [int(word) for word in path.read_text().split()]
    count, length, width = numbers[:3]
    columns = ["length", "width", "value"]
    if len(numbers) == 3 + 4 * count:
        columns = ["length", "width", "limit", "value"]
    elif len(numbers) != 3 + 3 * count:
        raise ValueError(f"{path.name} doesn't match its header")
    size = len(columns)
    pieces = pd.DataFrame(
        [numbers[start : start + size] for start in range(3, len(numbers), size)],
        columns=columns,
    )
    pieces.insert(0, "piece", range(1, count + 1))
    return Instance(stock=(length, width), pieces=pieces)


def find_cuts(instance: Instance) -> Cuts:
    """Find the plates and cuts that are enough for an optimal solution.

    Most cuts aren't needed, for three reasons:

    - Pieces can be pushed to one side of a plate. So a cut only needs to be at a
      position that is a sum of piece lengths (or widths), and plates can shrink to
      such a size.
    - The two parts can switch places. So the smaller part can always come first, and a
      cut never needs to be past the middle.
    - If no piece fits on one of the parts, the cut isn't needed, because a piece can
      also be taken from a larger plate.
    """
    sizes = list(zip(instance.pieces["length"], instance.pieces["width"], strict=True))
    lengths = _sums([length for length, _ in sizes], instance.stock[0])
    widths = _sums([width for _, width in sizes], instance.stock[1])

    def shrink(length: int, width: int) -> Plate:
        return (
            lengths[bisect_right(lengths, length) - 1],
            widths[bisect_right(widths, width) - 1],
        )

    def is_useful(plate: Plate) -> bool:
        return any(plate[0] >= size[0] and plate[1] >= size[1] for size in sizes)

    stock = shrink(*instance.stock)
    plates = [stock]
    found = {stock}
    cuts = []
    # The list grows while the loop runs, because cuts give new plates.
    for plate in plates:
        length, width = plate
        options = [
            ((position, width), shrink(length - position, width))
            for position in lengths
            if 0 < position <= length / 2
        ] + [
            ((length, position), shrink(length, width - position))
            for position in widths
            if 0 < position <= width / 2
        ]
        for parts in options:
            if all(is_useful(part) for part in parts):
                cuts.append((plate, parts))
                plates.extend(
                    part for part in dict.fromkeys(parts) if part not in found
                )
                found.update(parts)

    return Cuts(
        stock=_name(stock),
        plates=[_name(plate) for plate in plates],
        cuts=pd.DataFrame(
            [(number, _name(plate)) for number, (plate, _) in enumerate(cuts, start=1)],
            columns=["cut", "plate"],
        ),
        parts=pd.DataFrame(
            [
                (number, _name(part), count)
                for number, (_, parts) in enumerate(cuts, start=1)
                for part, count in Counter(parts).items()
            ],
            columns=["cut", "plate", "count"],
        ),
        fits=pd.DataFrame(
            [
                (_name(plate), piece)
                for plate in plates
                for piece, size in enumerate(sizes, start=1)
                if plate[0] >= size[0] and plate[1] >= size[1]
            ],
            columns=["plate", "piece"],
        ),
    )


def _sums(sizes: list[int], limit: int) -> list[int]:
    """Return all sums of sizes up to the limit. Each size can be used several times."""
    sums = [True] + [False] * limit
    for total in range(1, limit + 1):
        sums[total] = any(size <= total and sums[total - size] for size in sizes)
    return [total for total, possible in enumerate(sums) if possible]


def _name(plate: Plate) -> str:
    return f"{plate[0]}x{plate[1]}"
