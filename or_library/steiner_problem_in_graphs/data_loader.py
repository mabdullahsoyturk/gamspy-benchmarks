"""Read OR-Library problems for the Steiner problem in graphs into DataFrames."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    nodes: int  # the nodes are 1 to this number
    edges: pd.DataFrame  # start, end, cost
    terminals: list[int]  # the nodes that must be connected


def load(name: str) -> Data:
    """Load a problem by name, such as steinb1.

    The files dv80, dv160 and dv320 have 100 problems each, such as dv80-1.
    """
    file, _, number = name.partition("-")
    problems = parse(instances.locate(HERE, file).read_text(), many=file[:2] == "dv")
    if not number and len(problems) == 1:
        return problems[0]
    if not number.isdigit() or not 1 <= int(number) <= len(problems):
        raise ValueError(f"{name} isn't a name like steinb1 or dv80-1")
    return problems[int(number) - 1]


def parse(text: str, *, many: bool = False) -> list[Data]:
    """Return all problems of a file. Files with many start with their number."""
    numbers = iter(map(int, text.split()))
    problems = [read_problem(numbers) for _ in range(next(numbers) if many else 1)]
    if next(numbers, None) is not None:
        raise ValueError("The file has more numbers than its header says")
    return problems


def read_problem(numbers: Iterator[int]) -> Data:
    try:
        nodes, count = next(numbers), next(numbers)
        edges = [(next(numbers), next(numbers), next(numbers)) for _ in range(count)]
        terminals = [next(numbers) for _ in range(next(numbers))]
    except StopIteration as error:
        raise ValueError("The file has fewer numbers than its header says") from error
    return Data(
        nodes, pd.DataFrame(edges, columns=["start", "end", "cost"]), sorted(terminals)
    )


if __name__ == "__main__":
    # Read every file once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        text = instances.locate(HERE, name).read_text()
        for data in parse(text, many=name[:2] == "dv")[-1:]:
            print(name, data.nodes, len(data.edges), len(data.terminals))
