from functools import cache

import gamspy as gp
import numpy as np
import pytest

from common.reference import Proven, Published
from miplib.linear_to_program.data_loader import load
from miplib.linear_to_program.gamspy_model import get_program, solve

Value = tuple[int, ...]


def run(program: list[tuple[str, ...]], inputs: int) -> list[int]:
    """Run the program, and return the coefficients of its result."""
    values = {f"p{i + 1}": row for i, row in enumerate(np.eye(inputs, dtype=int))}
    for number, operands in enumerate(program, start=1):
        numbers = [values[name] for name in operands]
        values[f"x{number}"] = sum(numbers) if len(numbers) == 2 else -numbers[0]
    return values[f"x{len(program)}"].tolist()


@cache
def get_reachable(inputs: int, lines: int) -> dict[Value, int]:
    """Try all programs, and return the fewest lines for each function."""
    start = frozenset(tuple(map(int, row)) for row in np.eye(inputs, dtype=int))
    fewest, programs = {}, {start}
    for number in range(1, lines + 1):
        longer = set()
        for known in programs:
            new = {tuple(-x for x in one) for one in known}
            new |= {
                tuple(x + y for x, y in zip(one, two, strict=True))
                for one in known
                for two in known
            }
            for value in new:
                fewest.setdefault(value, number)
                longer.add(known | {value})
        programs = longer
    return fewest


def check(coefficients: list[int], reference: Proven | Published):
    model = solve(coefficients)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    program = get_program(model)
    assert reference.matches(len(program))
    assert run(program, len(coefficients)) == coefficients


@pytest.mark.parametrize(
    ("name", "objective"), [("l2p1", 6), ("l2p2", 8), ("l2p12", 5)]
)
def test_instances(name: str, objective: int):
    """The objective in MIPLIB counts the inputs from 0 and then the lines."""
    coefficients = load(name)
    lines = objective - len(coefficients) + 1
    check(coefficients, Published(lines, f"MIPLIB 2017, {name}", integer=True))


@pytest.mark.parametrize(
    "coefficients", [[2], [7], [-3], [-5], [1, 1], [2, -1], [-1, -1], [3, 2]]
)
def test_all_programs(coefficients: list[int]):
    lines = get_reachable(len(coefficients), 4)
    check(coefficients, Proven(lines[tuple(coefficients)], "all programs", True))
