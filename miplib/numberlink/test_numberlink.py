import gamspy as gp
import pytest

from miplib.numberlink.data_loader import Cell, Data, load
from miplib.numberlink.gamspy_model import build_model, get_cells, solve


def get_neighbors(data: Data, cell: Cell) -> list[Cell]:
    x, y = cell
    near = [(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)]
    return [(a, b) for a, b in near if 1 <= a <= data.columns and 1 <= b <= data.rows]


def get_solutions(data: Data) -> list[dict[Cell, int]]:
    """Try all ways to connect the numbers by paths without shortcuts."""
    ends = {cell for pair in data.pairs for cell in pair}
    solutions = []

    def go_on(number: int, used: dict[Cell, int], path: list[Cell]):
        if path[-1] == data.pairs[number][1]:
            used = used | dict.fromkeys(path, number + 1)
            if number + 1 == len(data.pairs):
                solutions.append(used)
            else:
                go_on(number + 1, used, [data.pairs[number + 1][0]])
            return
        for cell in get_neighbors(data, path[-1]):
            free = cell not in used and cell not in path
            shortcut = set(get_neighbors(data, cell)) & set(path[:-1])
            is_end = cell == data.pairs[number][1]
            if ((free and cell not in ends) or is_end) and not shortcut:
                go_on(number, used, [*path, cell])

    go_on(0, {}, [data.pairs[0][0]])
    return solutions


def check(data: Data, length: int | None = None) -> dict[Cell, int]:
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1
    cells = get_cells(model)
    for number, (start, end) in enumerate(data.pairs, start=1):
        # Walk along the path. No path has a shortcut, so there is one way to go.
        path = [start]
        while path[-1] != end:
            [cell] = [
                cell
                for cell in get_neighbors(data, path[-1])
                if cells.get(cell) == number and cell not in path
            ]
            path.append(cell)
        assert sorted(path) == sorted(c for c, n in cells.items() if n == number)
    assert model.objective_value == pytest.approx(len(cells) - len(data.pairs))
    if length is not None:
        assert model.objective_value == pytest.approx(length)
    return cells


def test_small_puzzle():
    data = load()
    [solution] = get_solutions(data)
    assert check(data) == solution


@pytest.mark.download
@pytest.mark.full_license
def test_original_puzzle():
    check(load("2012-06-28"))


@pytest.mark.download
def test_columns_and_rows():
    data = load("2012-03-15")
    assert (data.columns, data.rows, len(data.pairs)) == (12, 15, 16)


@pytest.mark.parametrize(
    "pairs",
    [
        [((1, 1), (3, 1)), ((2, 1), (2, 3))],
        [((1, 1), (4, 1)), ((2, 1), (3, 1))],
        [((2, 2), (4, 3)), ((3, 1), (3, 3))],
    ],
)
def test_all_solutions(pairs: list[tuple[Cell, Cell]]):
    """A path has to go around another one."""
    data = Data(columns=4, rows=4, pairs=pairs)
    lengths = [len(solution) - len(pairs) for solution in get_solutions(data)]
    check(data, min(lengths))


def test_impossible():
    data = Data(columns=2, rows=2, pairs=[((1, 1), (2, 2)), ((2, 1), (1, 2))])
    assert not get_solutions(data)
    model = build_model(data)
    solve(model)
    assert model.status == gp.ModelStatus.IntegerInfeasible
