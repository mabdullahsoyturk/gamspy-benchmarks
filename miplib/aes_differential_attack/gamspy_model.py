"""First step of a differential attack on AES, written in GAMSPy.

Decide which bytes of the state and of the key carry a difference in each round, so
that the rules of the cipher hold for these patterns, and so that the pattern has a
given number of active bytes.
"""

import itertools
import sys

import gamspy as gp

from miplib.aes_differential_attack.data_loader import Data, load

COLUMNS = 4  # of the state of AES
ROWS = range(4)


def build_model(data: Data, fewest: bool = False) -> gp.Model:
    """Return the model. It has a solution if a pattern with the target exists.

    With ``fewest``, it has no target and finds the fewest active bytes instead.
    """
    m = gp.Container()
    kc = data.key_columns
    last = data.rounds * COLUMNS  # columns of the state over all rounds
    components = kc + data.rounds * COLUMNS // kc

    def name(column: int) -> str:
        return f"c{column}"

    # Sets. A column of the state and the column of the round key with the same
    # number belong together. The key schedule makes the key columns one by one.
    c = gp.Set(m, "c", records=[name(x) for x in range(last)], description="columns")
    i = gp.Set(m, "i", records=[f"row{r}" for r in ROWS], description="rows")
    k = gp.Set(m, "k", records=[f"k{x}" for x in range(components)])
    c2 = gp.Alias(m, "c2", c)
    c3 = gp.Alias(m, "c3", c)
    i2 = gp.Alias(m, "i2", i)

    def relation(set_name: str, domain: list, records: list) -> gp.Set:
        return gp.Set(m, set_name, domain=domain, records=records)

    # The state of the next round, and the bytes that ShiftRows moves
    after_first = gp.Set(
        m, "after_first", domain=c, records=[name(x) for x in range(COLUMNS, last)]
    )
    has_next = gp.Set(
        m, "has_next", domain=c, records=[name(x) for x in range(last - COLUMNS)]
    )
    before = relation(
        "before", [c, c2], [(name(x), name(x - COLUMNS)) for x in range(COLUMNS, last)]
    )
    shift = relation(
        "shift",
        [c, c2, i],
        [
            (name(x), name(x - x % COLUMNS + (x % COLUMNS + r) % COLUMNS), f"row{r}")
            for x in range(last)
            for r in ROWS
        ],
    )
    # The key schedule: column x comes from x - kc and x - 1. If x is a multiple of
    # kc, the column x - 1 goes through RotWord (rot) and SubBytes first.
    first_key = gp.Set(m, "first_key", domain=c, records=[name(x) for x in range(kc)])
    rotated = gp.Set(
        m, "rotated", domain=c, records=[name(x) for x in range(kc, last, kc)]
    )
    plain = gp.Set(
        m,
        "plain",
        domain=c,
        records=[name(x) for x in range(kc, last) if x % kc],
    )
    back = relation("back", [c, c2], [(name(x), name(x - kc)) for x in range(kc, last)])
    left = relation("left", [c, c2], [(name(x), name(x - 1)) for x in range(kc, last)])
    rot = relation("rot", [i, i2], [(f"row{r}", f"row{(r + 1) % 4}") for r in ROWS])
    # The key columns that go through SubBytes in the next column of the schedule
    counted = gp.Set(
        m, "counted", domain=c, records=[name(x) for x in range(kc - 1, last, kc)]
    )
    # Components of the key: one for each byte of the first key, and one for the
    # result of SubBytes. The source numbers the second kind so that later ones are
    # beyond the last component, and so it doesn't make them. We do the same.
    own = relation(
        "own",
        [c, k],
        [(name(x), f"k{x}") for x in range(kc)]
        + [
            (name(x), f"k{x // kc * COLUMNS + x % COLUMNS}")
            for x in range(kc, last, kc)
            if x // kc * COLUMNS + x % COLUMNS < components
        ],
    )
    pair = relation(
        "pair",
        [c, c2],
        [(name(x), name(y)) for x, y in itertools.combinations(range(last), 2)],
    )
    triple = relation(
        "triple",
        [c, c2, c3],
        [tuple(map(name, t)) for t in itertools.combinations(range(last), 3)],
    )
    late_pair = relation(
        "late_pair",
        [c, c2],
        [
            (name(x), name(y))
            for x, y in itertools.combinations(range(COLUMNS, last), 2)
        ],
    )

    # Variables. All are 1 for a byte with a difference, or for a true statement.
    def binary(var_name: str, domain: list) -> gp.Variable:
        return gp.Variable(m, var_name, type="binary", domain=domain)

    state = binary("state", [c, i])  # after AddRoundKey
    shifted = binary("shifted", [c, i])  # after SubBytes and ShiftRows
    mixed = binary("mixed", [c, i])  # after MixColumns
    key = binary("key", [c, i])
    part = binary("part", [c, i, k])  # the components of a key byte
    same = binary("same", [c, c2, i])  # two key bytes have the same difference
    mds = binary("mds", c)  # MixColumns of the column is active
    several = binary("several", [c, i])  # a key byte has 2 or more components
    differs = binary("differs", [c, c2, i, k])  # two key bytes differ in a component
    before_sb = binary("before_sb", [c, c2])  # two bytes differ before SubBytes
    with_back = binary("with_back", [c, i, k])  # part from column x - kc, if active
    with_left = binary("with_left", [c, i, k])  # part from column x - 1, if active
    equal_shifted = gp.Variable(m, "equal_shifted", "positive", domain=[c, c2, i])
    equal_shifted.up[...] = 1
    equal_mixed = gp.Variable(m, "equal_mixed", "positive", domain=[c, c2, i])
    equal_mixed.up[...] = 1
    active = gp.Variable(m, "active", type="integer")
    active.up[...] = 2 * last * len(ROWS)
    if fewest:
        active.lo[...] = 1  # the pattern without differences doesn't count
    else:
        active.fx[...] = data.target
    mixed.fx[c, i].where[~has_next[c]] = 0

    def not_one(eq_name: str, where: tuple, a, b, d) -> None:
        """a + b + d is not 1: a difference can't come from nowhere (XOR of bytes)."""
        first = gp.Equation(m, f"{eq_name}_1", domain=[c, i])
        first[where] = a <= b + d
        second = gp.Equation(m, f"{eq_name}_2", domain=[c, i])
        second[where] = b <= a + d
        third = gp.Equation(m, f"{eq_name}_3", domain=[c, i])
        third[where] = d <= a + b

    # The number of active bytes. The key columns before SubBytes count too.
    count = gp.Equation(m, "count")
    count[...] = active == gp.Sum([c, i], shifted[c, i]) + gp.Sum(
        [counted[c], i], key[c, i]
    )

    # AddRoundKey: the state after MixColumns of the round before, and the round key
    mixed_before = gp.Sum(before[c, c2], mixed[c2, i])
    not_one("add_key", (after_first[c], i), mixed_before, key[c, i], state[c, i])
    # ShiftRows moves the bytes of a row. SubBytes keeps a difference.
    shift_rows = gp.Equation(m, "shift_rows", domain=[c, i])
    shift_rows[c, i] = shifted[c, i] == gp.Sum(shift[c, c2, i], state[c2, i])
    # MixColumns: a column with a difference has at least 5 active bytes in and out
    column_bytes = gp.Sum(i, shifted[c, i] + mixed[c, i])
    mix_low = gp.Equation(m, "mix_low", domain=c)
    mix_low[has_next[c]] = column_bytes >= 5 * mds[c]
    mix_in = gp.Equation(m, "mix_in", domain=[c, i])
    mix_in[has_next[c], i] = shifted[c, i] <= mds[c]
    mix_out = gp.Equation(m, "mix_out", domain=[c, i])
    mix_out[has_next[c], i] = mixed[c, i] <= mds[c]

    # Key schedule
    back_key = gp.Sum(back[c, c2], key[c2, i])
    left_key = gp.Sum(left[c, c2], key[c2, i])
    rot_key = gp.Sum([left[c, c2], rot[i, i2]], key[c2, i2])
    first_part = gp.Equation(m, "first_part", domain=[c, i, k])
    first_part[first_key[c], i, k].where[own[c, k]] = part[c, i, k] == key[c, i]
    part.fx[c, i, k].where[first_key[c] & ~own[c, k]] = 0
    new_part = gp.Equation(m, "new_part", domain=[c, i, k])
    new_part[rotated[c], i, k].where[own[c, k]] = part[c, i, k] == rot_key
    old_part = gp.Equation(m, "old_part", domain=[c, i, k])
    old_part[rotated[c], i, k].where[~own[c, k]] = part[c, i, k] == gp.Sum(
        back[c, c2], part[c2, i, k]
    )
    not_one("rotated_xor", (rotated[c], i), back_key, rot_key, key[c, i])
    not_one("plain_xor", (plain[c], i), back_key, left_key, key[c, i])
    # In a plain column, two of the three bytes are equal if the third has none
    same_back_left = gp.Equation(m, "same_back_left", domain=[c, i])
    same_back_left[plain[c], i] = (
        gp.Sum([back[c, c2], left[c, c3]], same[c2, c3, i]) == 1 - key[c, i]
    )
    same_key_back = gp.Equation(m, "same_key_back", domain=[c, i])
    same_key_back[plain[c], i] = gp.Sum(back[c, c2], same[c2, c, i]) == 1 - left_key
    same_key_left = gp.Equation(m, "same_key_left", domain=[c, i])
    same_key_left[plain[c], i] = gp.Sum(left[c, c2], same[c2, c, i]) == 1 - back_key
    # The components of a plain column: XOR of those of the active bytes
    back_part = gp.Sum(back[c, c2], part[c2, i, k])
    left_part = gp.Sum(left[c, c2], part[c2, i, k])
    back_only_part = gp.Equation(m, "back_only_part", domain=[c, i, k])
    back_only_part[plain[c], i, k] = with_back[c, i, k] <= back_part
    back_only_key = gp.Equation(m, "back_only_key", domain=[c, i, k])
    back_only_key[plain[c], i, k] = with_back[c, i, k] <= back_key
    left_only_part = gp.Equation(m, "left_only_part", domain=[c, i, k])
    left_only_part[plain[c], i, k] = with_left[c, i, k] <= left_part
    left_only_key = gp.Equation(m, "left_only_key", domain=[c, i, k])
    left_only_key[plain[c], i, k] = with_left[c, i, k] <= left_key
    back_both = gp.Equation(m, "back_both", domain=[c, i, k])
    back_both[plain[c], i, k] = with_back[c, i, k] >= back_part + back_key - 1
    left_both = gp.Equation(m, "left_both", domain=[c, i, k])
    left_both[plain[c], i, k] = with_left[c, i, k] >= left_part + left_key - 1
    xb, xl, xp = with_back[c, i, k], with_left[c, i, k], part[c, i, k]
    xor_up = gp.Equation(m, "xor_up", domain=[c, i, k])
    xor_up[plain[c], i, k] = xp <= xb + xl
    xor_down = gp.Equation(m, "xor_down", domain=[c, i, k])
    xor_down[plain[c], i, k] = xp <= 2 - xb - xl
    xor_back = gp.Equation(m, "xor_back", domain=[c, i, k])
    xor_back[plain[c], i, k] = xp >= xb - xl
    xor_left = gp.Equation(m, "xor_left", domain=[c, i, k])
    xor_left[plain[c], i, k] = xp >= xl - xb
    # A key byte with one component has a difference, and one with none has none
    parts = gp.Sum(k, part[c, i, k]) + key[c, i]
    later = gp.Set(m, "later", domain=c, records=[name(x) for x in range(kc, last)])
    not_single_low = gp.Equation(m, "not_single_low", domain=[c, i])
    not_single_low[later[c], i] = parts >= 2 * several[c, i]
    single_part = gp.Equation(m, "single_part", domain=[c, i, k])
    single_part[later[c], i, k] = part[c, i, k] <= several[c, i]
    single_key = gp.Equation(m, "single_key", domain=[c, i])
    single_key[later[c], i] = key[c, i] <= several[c, i]

    # Equal key bytes. Only pairs with the first column first have this variable.
    same.fx[c, c2, i].where[~pair[c, c2]] = 0
    same_value_1 = gp.Equation(m, "same_value_1", domain=[c, c2, i])
    same_value_1[pair[c, c2], i] = key[c, i] - key[c2, i] <= 1 - same[c, c2, i]
    same_value_2 = gp.Equation(m, "same_value_2", domain=[c, c2, i])
    same_value_2[pair[c, c2], i] = key[c2, i] - key[c, i] <= 1 - same[c, c2, i]
    # Bytes with the same components are equal
    same_parts = gp.Equation(m, "same_parts", domain=[c, c2, i])
    same_parts[pair[c, c2], i] = gp.Sum(k, differs[c, c2, i, k]) >= 1 - same[c, c2, i]
    differs_1 = gp.Equation(m, "differs_1", domain=[c, c2, i, k])
    differs_1[pair[c, c2], i, k] = (
        differs[c, c2, i, k] <= part[c, i, k] + part[c2, i, k]
    )
    differs_2 = gp.Equation(m, "differs_2", domain=[c, c2, i, k])
    differs_2[pair[c, c2], i, k] = (
        differs[c, c2, i, k] <= 2 - part[c, i, k] - part[c2, i, k]
    )
    # Two bytes without a difference are equal
    zeros_same = gp.Equation(m, "zeros_same", domain=[c, c2, i])
    zeros_same[pair[c, c2], i] = key[c, i] + key[c2, i] + same[c, c2, i] >= 1
    # Transitivity: of three pairs, not exactly two are equal
    ab, ac, bc = same[c, c2, i], same[c, c3, i], same[c2, c3, i]
    transitive_1 = gp.Equation(m, "transitive_1", domain=[c, c2, c3, i])
    transitive_1[triple[c, c2, c3], i] = ab + ac - bc <= 1
    transitive_2 = gp.Equation(m, "transitive_2", domain=[c, c2, c3, i])
    transitive_2[triple[c, c2, c3], i] = ab + bc - ac <= 1
    transitive_3 = gp.Equation(m, "transitive_3", domain=[c, c2, c3, i])
    transitive_3[triple[c, c2, c3], i] = ac + bc - ab <= 1

    # MixColumns between two columns of the same row of rounds 1 and later
    def below(variable: gp.Variable, column: gp.Set) -> gp.Sum:
        return gp.Sum(before[column, c3], variable[c3, i])

    s_a, s_b = below(shifted, c), below(shifted, c2)
    y_a, y_b = below(mixed, c), below(mixed, c2)
    x_a, x_b, k_a, e = state[c, i], state[c2, i], key[c, i], same[c, c2, i]
    # The bytes before SubBytes differ if one of these is true for a row
    d = before_sb[c, c2]
    after_sr_1 = gp.Equation(m, "after_sr_1", domain=[c, c2, i])
    after_sr_1[late_pair[c, c2], i] = d >= s_a - s_b
    after_sr_2 = gp.Equation(m, "after_sr_2", domain=[c, c2, i])
    after_sr_2[late_pair[c, c2], i] = d >= s_b - s_a
    after_mc_1 = gp.Equation(m, "after_mc_1", domain=[c, c2, i])
    after_mc_1[late_pair[c, c2], i] = d >= y_a - y_b
    after_mc_2 = gp.Equation(m, "after_mc_2", domain=[c, c2, i])
    after_mc_2[late_pair[c, c2], i] = d >= y_b - y_a
    other_keys = gp.Equation(m, "other_keys", domain=[c, c2, i])
    other_keys[late_pair[c, c2], i] = d >= 1 - e - x_a - x_b
    same_key_1 = gp.Equation(m, "same_key_1", domain=[c, c2, i])
    same_key_1[late_pair[c, c2], i] = d >= e + k_a + x_a - x_b - 2
    same_key_2 = gp.Equation(m, "same_key_2", domain=[c, c2, i])
    same_key_2[late_pair[c, c2], i] = d >= e + k_a + x_b - x_a - 2
    equal_s = gp.Equation(m, "equal_s", domain=[c, c2, i])
    equal_s[late_pair[c, c2], i] = equal_shifted[c, c2, i] >= 1 - s_a - s_b
    equal_y1 = gp.Equation(m, "equal_y1", domain=[c, c2, i])
    equal_y1[late_pair[c, c2], i] = equal_mixed[c, c2, i] >= e - x_a - x_b
    equal_y2 = gp.Equation(m, "equal_y2", domain=[c, c2, i])
    equal_y2[late_pair[c, c2], i] = equal_mixed[c, c2, i] >= 1 - y_a - y_b
    pair_mds = gp.Equation(m, "pair_mds", domain=[c, c2])
    pair_mds[late_pair[c, c2]] = gp.Sum(
        i, equal_shifted[c, c2, i] + equal_mixed[c, c2, i]
    ) <= 3 + 5 * (1 - before_sb[c, c2])

    if fewest:
        return gp.Model(
            m,
            "aes_differential_attack",
            equations=m.getEquations(),
            problem=gp.Problem.MIP,
            sense=gp.Sense.MIN,
            objective=active,
        )
    return gp.Model(
        m,
        "aes_differential_attack",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.FEASIBILITY,
    )


def main() -> None:
    """Solve an instance, or find the fewest active bytes for 4 rounds of AES-128."""
    fewest = len(sys.argv) == 1
    model = build_model(Data(4, 128, 0) if fewest else load(sys.argv[1]), fewest)
    model.solve(solver="CPLEX", options=gp.Options(threads=4))
    if model.status in (
        gp.ModelStatus.InfeasibleGlobal,
        gp.ModelStatus.IntegerInfeasible,
    ):
        print("No pattern has this number of active bytes.")
        return
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No result: {model.status.name}")

    m = model.container
    if fewest:
        print(f"Fewest active bytes: {model.objective_value:.0f}")
    print("Active bytes after ShiftRows (x) and in the key (k):")
    shifted, key = m["shifted"].toDict(), m["key"].toDict()
    for column in m["c"].toList():
        rows = "".join(
            ("x" if shifted.get((column, row), 0) > 0.5 else ".")
            + ("k" if key.get((column, row), 0) > 0.5 else ".")
            + " "
            for row in m["i"].toList()
        )
        print(f"{column:>4}: {rows}")


if __name__ == "__main__":
    main()
