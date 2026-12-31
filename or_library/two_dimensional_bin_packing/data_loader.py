"""Read the OR-Library spreadsheet for two-dimensional bin packing into DataFrames.

The spreadsheet contains several problems. A name such as binpacktwo-ngcut1 stands for
the problem ngcut1.
"""

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent

type Size = tuple[int, int]  # width and height


@dataclass(frozen=True)
class Data:
    bins: pd.DataFrame  # bin, width, height: every bin that can be used
    items: pd.DataFrame  # item, width, height, count: same sizes are counted together
    x_positions: list[int]  # where the left side of an item can be
    y_positions: list[int]  # where the lower side of an item can be


def load(name: str) -> Data:
    """Load a problem by name, such as binpacktwo-ngcut1."""
    file, _, problem = name.partition("-")
    problems = load_file(file)
    if problem not in problems:
        raise ValueError(f"Use {file}- and one of these: {', '.join(problems)}")
    return make_data(*problems[problem])


def load_file(file: str) -> dict[str, tuple[list[Size], list[Size]]]:
    """Return the sizes of the bins and the items for each problem in the file."""
    path = instances.locate(HERE, file)
    sheets = pd.read_excel(path, sheet_name=None, header=None, engine="calamine")
    problems = {}

    # Problems from the literature. Each one has a single size of bin.
    for sheet in ("cgcut", "gcut", "ngcut"):
        cells = sheets[sheet]
        for row, column in _find(cells, sheet + r"\d+"):
            items = _read_table(cells, row, column + 1)
            [(objects, _)] = _find(cells[[column]], "objects")
            [bin_size] = _read_table(cells, objects, column + 1)
            # The spreadsheet has a number of bins too, but it is too low for cgcut3.
            # So list as many bins as a simple packing needs instead.
            bins = [bin_size] * count_bins(bin_size, items)
            problems[cells.at[row, column]] = (bins, items)

    # Problems of Hopper and Turton. The five problems on a sheet have the same bins.
    for sheet in ("M1", "M2", "M3"):
        [(row, column)] = _find(sheets["objects"], sheet)
        table = _read_table(sheets["objects"], row, column - 2, columns=3)
        bins = [
            (width, height) for width, height, number in table for _ in range(number)
        ]
        cells = sheets[sheet]
        for row, column in _find(cells, sheet + "[a-e]"):
            problems[cells.at[row, column]] = (
                bins,
                _read_table(cells, row, column - 1),
            )
    return problems


def _find(cells: pd.DataFrame, pattern: str) -> list[tuple[int, int]]:
    """Return the row and column of each cell with a text that matches the pattern."""
    return [
        (row, column)
        for column in cells
        for row, value in cells[column].items()
        if isinstance(value, str) and re.fullmatch(pattern, value)
    ]


def _read_table(cells: pd.DataFrame, row: int, column: int, columns: int = 2) -> list:
    """Read the first rows below a cell that have a number in each column."""
    table = cells.loc[row:, column : column + columns - 1]
    rows: list[tuple[int, ...]] = []
    for values in table.itertuples(index=False, name=None):
        if all(isinstance(value, int | float) and value > 0 for value in values):
            rows.append(tuple(int(value) for value in values))
        elif rows:
            break
    return rows


def make_data(bins: list[Size], items: list[Size]) -> Data:
    """Count items of the same size, and list the positions where items can be."""
    counts = Counter(items)
    return Data(
        bins=pd.DataFrame(
            [(number, *size) for number, size in enumerate(bins, start=1)],
            columns=["bin", "width", "height"],
        ),
        items=pd.DataFrame(
            [
                (number, *size, count)
                for number, (size, count) in enumerate(counts.items(), start=1)
            ],
            columns=["item", "width", "height", "count"],
        ),
        x_positions=find_positions(
            [width for width, _ in items], max(width for width, _ in bins)
        ),
        y_positions=find_positions(
            [height for _, height in items], max(height for _, height in bins)
        ),
    )


def find_positions(sizes: list[int], limit: int) -> list[int]:
    """List all sums of item sizes that are smaller than the bin.

    Items can be pushed to the left and down until they touch another item or the side
    of the bin. So their sides start at 0 or at a sum of sizes of other items.
    """
    positions = {0}
    for size in sizes:
        positions |= {start + size for start in positions if start + size < limit}
    return sorted(positions)


def count_bins(bin_size: Size, items: list[Size]) -> int:
    """Return how many bins a simple packing needs: rows of items, sorted by height."""
    width, height = bin_size
    bins: list[list[list[int]]] = []  # height and free width of each row, per bin
    for item_width, item_height in sorted(items, key=lambda size: -size[1]):
        for rows in bins:
            row = next((row for row in rows if row[1] >= item_width), None)
            if row:
                row[1] -= item_width
                break
            if sum(row[0] for row in rows) + item_height <= height:
                rows.append([item_height, width - item_width])
                break
        else:
            bins.append([[item_height, width - item_width]])
    return len(bins)


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for file in instances.names(HERE):
        for problem, (bins, items) in load_file(file).items():
            print(f"{file}-{problem}", len(bins), len(items))
