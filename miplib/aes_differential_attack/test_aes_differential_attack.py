import itertools

import gamspy as gp
import pytest

from miplib.aes_differential_attack.data_loader import Data, load
from miplib.aes_differential_attack.gamspy_model import build_model

FOUND = (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
NONE = (gp.ModelStatus.InfeasibleGlobal, gp.ModelStatus.IntegerInfeasible)


def check(data: Data, m: gp.Container) -> int:
    """Check the rules of the source model in plain Python. Return the active bytes.

    The rules are written as in the MiniZinc model, with columns numbered over all
    rounds: column x is column x % 4 of round x // 4.
    """
    last, kc = 4 * data.rounds, data.key_columns
    components = kc + data.rounds * 4 // kc

    def table(name: str, *sizes: int) -> dict:
        values = {
            tuple(int(label.lstrip("crowk")) for label in key): round(value)
            for key, value in m[name].toDict().items()
        }
        return {
            key: values.get(key, 0) for key in itertools.product(*map(range, sizes))
        }

    x = table("state", last, 4)
    sr = table("shifted", last, 4)
    y = table("mixed", last - 4, 4)
    dk = table("key", last, 4)
    comp = table("part", last, 4, components)
    pairs = table("same", last, last, 4)

    def eq(i: int, a: int, b: int) -> int:
        """The source has the diagonal too. It can be 1, which allows the most."""
        return 1 if a == b else pairs[min(a, b), max(a, b), i]

    def xor(a: int, b: int, c: int) -> bool:
        return a + b + c != 1

    total = sum(sr.values()) + sum(
        dk[c, i] for c in range(kc - 1, last, kc) for i in range(4)
    )
    for c, i in itertools.product(range(last), range(4)):
        assert sr[c, i] == x[c - c % 4 + (c % 4 + i) % 4, i]
        if c >= 4:
            assert xor(y[c - 4, i], dk[c, i], x[c, i])
    for c in range(last - 4):
        assert sum(sr[c, i] + y[c, i] for i in range(4)) in (0, 5, 6, 7, 8)

    # Key schedule
    for c, i in itertools.product(range(last), range(4)):
        a, b = c - kc, c - 1
        if c < kc:
            assert all(
                comp[c, i, k] == (dk[c, i] if k == c else 0) for k in range(components)
            )
            continue
        if c % kc == 0:
            new = c // kc * 4 + c % 4
            for k in range(components):
                wanted = dk[b, (i + 1) % 4] if k == new else comp[a, i, k]
                assert comp[c, i, k] == wanted
            assert xor(dk[a, i], dk[b, (i + 1) % 4], dk[c, i])
        else:
            assert xor(dk[a, i], dk[b, i], dk[c, i])
            assert eq(i, b, a) == 1 - dk[c, i]
            assert eq(i, c, a) == 1 - dk[b, i]
            assert eq(i, c, b) == 1 - dk[a, i]
            for k in range(components):
                assert comp[c, i, k] == int(
                    comp[a, i, k] * dk[a, i] != comp[b, i, k] * dk[b, i]
                )
        assert sum(comp[c, i, k] for k in range(components)) + dk[c, i] != 1

    # Equal key bytes
    for a, b in itertools.combinations(range(last), 2):
        for i in range(4):
            if eq(i, a, b):
                assert dk[a, i] == dk[b, i]
            if all(comp[a, i, k] == comp[b, i, k] for k in range(components)):
                assert eq(i, a, b) == 1
            assert dk[a, i] + dk[b, i] + eq(i, a, b) != 0
            for c in range(last):
                assert eq(i, a, c) + eq(i, a, b) + eq(i, b, c) != 2

    # MixColumns between columns of different rounds or places
    for a, b in itertools.combinations(range(4, last), 2):
        differ = any(
            sr[a - 4, i] != sr[b - 4, i]
            or y[a - 4, i] != y[b - 4, i]
            or eq(i, a, b) + x[a, i] + x[b, i] == 0
            or (eq(i, a, b) + dk[a, i] == 2 and x[a, i] != x[b, i])
            for i in range(4)
        )
        equal_sr = sum(sr[a - 4, i] + sr[b - 4, i] == 0 for i in range(4))
        equal_y = sum(
            (eq(i, a, b) == 1 and x[a, i] + x[b, i] == 0)
            or y[a - 4, i] + y[b - 4, i] == 0
            for i in range(4)
        )
        if differ:
            assert equal_sr + equal_y <= 3
    return total


def solve(data: Data, fewest: bool = False) -> gp.Model:
    model = build_model(data, fewest)
    model.solve(solver="CPLEX", options=gp.Options(threads=4))
    return model


@pytest.mark.full_license
def test_three_rounds():
    """Gerault, Minier and Solnon (2016), Table 1: the fewest active bytes are 5."""
    model = solve(Data(3, 128, 0), fewest=True)
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert model.objective_value == 5
    assert check(Data(3, 128, 5), model.container) == 5


@pytest.mark.full_license
@pytest.mark.parametrize(("target", "found"), [(4, False), (5, True)])
def test_three_rounds_target(target: int, found: bool):
    data = Data(3, 128, target)
    model = solve(data)
    assert model.status in (FOUND if found else NONE)
    if found:
        assert check(data, model.container) == target


@pytest.mark.full_license
def test_four_rounds():
    """Gerault, Minier and Solnon (2016), Table 1: the fewest active bytes are 12."""
    model = solve(Data(4, 128, 0), fewest=True)
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert model.objective_value == 12
    assert check(Data(4, 128, 12), model.container) == 12


@pytest.mark.full_license
def test_aes_192():
    """The key schedule of AES-192 has 6 columns. Our result, checked with the rules."""
    model = solve(Data(3, 192, 0), fewest=True)
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert model.objective_value == 1
    assert check(Data(3, 192, 1), model.container) == 1


# Parts of patterns that break one rule. MixColumns: a column with 4 active bytes
# in and out. Plain key column: column 5 is the XOR of columns 1 and 4, so if it has
# no difference, the bytes of columns 1 and 4 are equal. Rotated key column: column 4
# is the XOR of column 0 and SubWord(RotWord) of column 3, and a difference can't
# come from nowhere (the rules of the components also forbid this one). Key bytes:
# two bytes without a difference that are not equal.
BROKEN = {
    "mix_columns": {
        "shifted": {("c0", f"row{r}"): v for r, v in enumerate([1, 0, 0, 0])},
        "mixed": {("c0", f"row{r}"): v for r, v in enumerate([1, 1, 1, 0])},
    },
    "plain_key_column": {
        "key": {("c1", "row0"): 1, ("c4", "row0"): 1, ("c5", "row0"): 0},
        "same": {("c1", "c4", "row0"): 0},
    },
    "rotated_key_column": {
        "key": {("c0", "row0"): 0, ("c3", "row1"): 1, ("c4", "row0"): 0},
    },
    "zero_keys_equal": {
        "key": {("c5", "row2"): 0, ("c10", "row2"): 0},
        "same": {("c5", "c10", "row2"): 0},
    },
}


@pytest.mark.full_license
@pytest.mark.parametrize("rule", BROKEN)
def test_broken_rule(rule: str):
    model = build_model(Data(3, 128, 0), fewest=True)
    for variable, values in BROKEN[rule].items():
        for index, value in values.items():
            model.container[variable].fx[index] = value
    model.solve(solver="CPLEX", options=gp.Options(threads=4))
    assert model.status in NONE


def test_data():
    assert load() == Data(5, 128, 16)
    assert load("kb192_n7_obj10") == Data(7, 192, 10)
