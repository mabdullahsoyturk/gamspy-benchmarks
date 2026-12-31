"""Read OR-Library capacitated minimal spanning tree problems into DataFrames.

A name such as tc40-1-10 stands for the problem tc40-1 with a capacity of 10, because
the capacity isn't in the files. The tc and te problems are in the archive capmstnew,
and the cm problems in the file capmst2.
"""

from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    capacity: int
    places: pd.DataFrame  # place, demand: place 0 is the center
    costs: pd.DataFrame  # start, end, cost: both directions of each connection


def load(name: str) -> Data:
    """Load a problem by name, such as tc40-1-10 or cm50r1-200."""
    problem, _, capacity = name.rpartition("-")
    if problem not in names() or not capacity.isdigit():
        raise ValueError(
            "Use a name such as tc40-1-10, for tc40-1 with a capacity of 10"
        )
    if problem.startswith("cm"):
        return make_data(*read_cm(problem), int(capacity))
    with ZipFile(instances.locate(HERE, "capmstnew")) as archive:
        text = archive.read(find_files(archive)[problem]).decode()
    return make_data(*parse(text), int(capacity))


def names() -> list[str]:
    """Return the names of all problems, without the capacity."""
    with ZipFile(instances.locate(HERE, "capmstnew")) as archive:
        found = list(find_files(archive))
    return found + [f"cm{size}r{i}" for size in (50, 100, 200) for i in range(1, 6)]


def find_files(archive: ZipFile) -> dict[str, str]:
    """Return the file of each problem, such as TC4001.DAT for tc40-1."""
    files = {}
    for file in archive.namelist():
        problem = file.lower().removesuffix(".dat")
        if "-" not in problem:
            problem = f"{problem[:4]}-{problem[5:]}"
        files[problem] = file
    return files


def parse(text: str) -> tuple[list[int], list[list[int]]]:
    """Return the demands and the cost matrix of a tc or te problem."""
    header, *lines = text.splitlines()
    size = int(header.split()[0]) + 1
    # Each number has four characters, and there isn't always a space in between.
    numbers = [
        int(line[k : k + 4])
        for line in lines
        for k in range(0, len(line.rstrip()), 4)
        if line[k : k + 4].strip()
    ]
    # Some files have another number at the end, which OR-Library doesn't explain.
    if len(numbers) not in (size * size, size * size + 1):
        raise ValueError("The number of costs doesn't match the header")
    return [1] * (size - 1), split(numbers[: size * size], size)


def read_cm(problem: str) -> tuple[list[int], list[list[int]]]:
    """Return the demands and the cost matrix of a cm problem."""
    blocks: dict[str, list[int]] = {}
    for line in instances.locate(HERE, "capmst2").read_text().splitlines():
        words = line.split()
        if words and words[0].endswith(".dat"):
            numbers = blocks[words[0].removesuffix(".dat")] = []
        elif not line.strip().startswith("---"):
            numbers += map(int, words)
    # All problems of the same size share the demands.
    demands = blocks["priz" + problem[2:].split("r")[0] + "r"]
    size, *costs = blocks[problem]
    if len(demands) != size - 1 or len(costs) != size * size:
        raise ValueError(f"{problem} doesn't match its header")
    return demands, split(costs, size)


def split(numbers: list[int], size: int) -> list[list[int]]:
    return [numbers[k * size : (k + 1) * size] for k in range(size)]


def make_data(demands: list[int], matrix: list[list[int]], capacity: int) -> Data:
    if min(demands) <= 0:
        raise ValueError("Each demand must be positive")
    if max(demands) > capacity:
        raise ValueError("A place needs more than the capacity")
    size = len(matrix)
    # The center is the last place in the files. Here, it is place 0.
    order = [size - 1, *range(size - 1)]
    costs = [
        (i, j, matrix[order[i]][order[j]])
        for i in range(size)
        for j in range(size)
        if i != j
    ]
    if any(matrix[i][j] != matrix[j][i] for i in range(size) for j in range(i)):
        raise ValueError("The costs of the two directions differ")
    return Data(
        capacity,
        pd.DataFrame(enumerate([0, *demands]), columns=["place", "demand"]),
        pd.DataFrame(costs, columns=["start", "end", "cost"]),
    )


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for problem in names():
        try:
            data = load(f"{problem}-200")
        except ValueError as error:
            print(problem, error)
        else:
            print(problem, len(data.places) - 1, data.places["demand"].sum())
