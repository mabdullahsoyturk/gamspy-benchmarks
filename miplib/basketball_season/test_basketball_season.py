from dataclasses import replace
from itertools import pairwise, product

import gamspy as gp
import pytest

from miplib.basketball_season.data_loader import MIRROR, ROUNDS, TEAMS, Data, load
from miplib.basketball_season.gamspy_model import build_model, get_schedule, solve

FREE = load("tight2")
ORDERED = load("tight4")


def find_schedule(data: Data) -> dict[int, list[tuple[str, str]]] | None:
    model = build_model(data)
    solve(model)
    if model.status == gp.ModelStatus.IntegerInfeasible:
        return None
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    schedule = get_schedule(model)
    check_schedule(data, schedule)
    return schedule


def check_schedule(data: Data, schedule: dict[int, list[tuple[str, str]]]):
    """Check all rules with the letters H, A and B for each team and round."""
    games = [game for games in schedule.values() for game in games]
    pairs = product(TEAMS, TEAMS)
    assert sorted(games) == sorted(pair for pair in pairs if pair[0] != pair[1])
    for team in TEAMS:
        letters = ""
        for games in schedule.values():
            mine = [
                "A" if away == team else "H" for away, h in games if team in (away, h)
            ]
            assert len(mine) <= 1
            letters += mine[0] if mine else "B"
        assert letters.count("B") == 2
        weekends = letters[1::2]
        assert len(weekends) == 9
        for days, longest in [(letters, 4), (weekends, 3)]:
            assert "AAA" not in days
            assert "HHH" not in days
            assert "AAAA" not in days.replace("B", "A")
            assert "H" * (longest + 1) not in days.replace("B", "H")
        for number in ROUNDS:
            assert letters[number - 1] in data.allowed.get((team, number), "HAB")
        if data.fair_weekends:
            assert letters[-2:] != "AA"
            assert sorted(weekends) == [*"AAAABHHHH"]
            assert weekends[:5].count("A") <= 3
        if team not in data.strong:
            against = [
                [(a, h) for a, h in games if team in (a, h)]
                for games in schedule.values()
            ]
            at_strong = [any(h in data.strong for _, h in day) for day in against]
            assert not any(a and b for a, b in pairwise(at_strong))
            top = {*data.strong, *data.third_strong}
            hard = "".join(
                "x" if any({*game} & top - {team} for game in day) else "-"
                for day in against
            )
            assert team in top or "xxx" not in hard
    if data.mirror:
        for first, second in MIRROR.items():
            assert {(h, a) for a, h in schedule[first]} == set(schedule[second])
    for pairs, rounds, fewest in data.popular:
        both = {*pairs, *((b, a) for a, b in pairs)}
        assert sum(game in both for t in rounds for game in schedule[t]) >= fewest


@pytest.mark.parametrize("name", ["tight2", "tight4", "tight5"])
def test_instances(name: str):
    assert find_schedule(load(name))


def set_letters(team: str, letters: str, start: int, step: int = 1) -> dict:
    return {
        (team, start + step * n): letter
        for n, letter in enumerate(letters)
        if letter != "."
    }


@pytest.mark.parametrize("step", [1, 2])
@pytest.mark.parametrize("letters", ["AAA", "HHH", "AABA", "HHBH"])
def test_bad_rows(letters: str, step: int):
    # With step 2, only the weekends count. On all days, 5 rounds need a game away.
    if (letters, step) == ("HHBH", 1):
        letters = "HHBHH"
    allowed = set_letters("GT", letters, 4, step)
    assert find_schedule(replace(FREE, allowed=allowed)) is None


def test_good_rows():
    allowed = (
        set_letters("Clemson", "AABH", 5)
        | set_letters("Duke", "HHBHA", 8)
        | set_letters("GT", "AABH", 2, step=2)
        | set_letters("FSU", "HHBA", 12, step=2)
    )
    assert find_schedule(replace(FREE, allowed=allowed))


@pytest.mark.parametrize(
    "allowed",
    [
        # Two games away at the end
        set_letters("GT", "AA", 17),
        # Five home games, five games away, or two byes on weekends
        set_letters("GT", "HH.HH.H", 2, step=2),
        set_letters("GT", "AA.AA.A", 2, step=2) | set_letters("GT", "H", 6),
        set_letters("GT", "B...B", 4, step=2),
        # Four games away on the first five weekends
        set_letters("GT", "AAHAA", 2, step=2),
    ],
)
def test_weekends(allowed: dict):
    assert find_schedule(replace(FREE, allowed=allowed))
    assert find_schedule(replace(FREE, allowed=allowed, fair_weekends=True)) is None


def test_mirror():
    # Round 8 has the same games as round 1, and so also the same bye.
    allowed = {("GT", 1): "B", ("GT", 8): "HA"}
    assert find_schedule(replace(FREE, allowed=allowed))
    assert find_schedule(replace(ORDERED, allowed=allowed)) is None


def set_games(team: str, others: list[str], letters: str, start: int) -> Data:
    """Give a team these games, one after the other."""
    popular = [
        ([(team, other)], range(number, number + 1), 1)
        for number, other in enumerate(others, start)
    ]
    return replace(FREE, popular=popular, allowed=set_letters(team, letters, start))


STRONG = {"strong": ("Duke", "UNC"), "third_strong": ("Wake",)}


@pytest.mark.parametrize(
    ("team", "others", "letters", "start"),
    [
        ("GT", ["Duke", "UNC"], "AA", 5),
        ("GT", ["Duke", "UNC"], "AA", 17),
        ("Wake", ["Duke", "UNC"], "AA", 5),
        ("GT", ["Duke", "Wake", "UNC"], "AHA", 5),
        ("GT", ["Duke", "Wake", "UNC"], "AHA", 16),
    ],
)
def test_strong_teams(team: str, others: list[str], letters: str, start: int):
    data = set_games(team, others, letters, start)
    assert find_schedule(data)
    assert find_schedule(replace(data, **STRONG)) is None


@pytest.mark.parametrize(
    ("team", "others", "letters"),
    [
        # Only games away count.
        ("GT", ["Duke", "UNC"], "HA"),
        # The rule for three games is not for the best teams themselves.
        ("Wake", ["Duke", "UNC", "Duke"], "AHH"),
    ],
)
def test_allowed_games(team: str, others: list[str], letters: str):
    assert find_schedule(replace(set_games(team, others, letters, 5), **STRONG))


def test_data():
    # All numbers here are from the page of Walser, and not from the loader.
    first, second = [1, 2, 3, 4, 5, 6, 7, 10, 11], [8, 9, 12, 13, 14, 15, 16, 17, 18]
    assert list(MIRROR.items()) == list(zip(first, second, strict=True))
    assert load("tight2") == Data()
    assert load("tight4") == Data(mirror=True, fair_weekends=True)
    data = load("tight5")
    assert (data.mirror, data.fair_weekends) == (True, True)
    assert (data.strong, data.third_strong) == (("Duke", "UNC"), ("Wake",))
    popular = {
        (" ".join("-".join(sorted(pair)) for pair in pairs), rounds[0], rounds[-1], few)
        for pairs, rounds, few in data.popular
    }
    assert popular == {
        ("Duke-UNC Clemson-GT NCSU-Wake Maryland-Virginia", 18, 18, 3),
        ("UNC-Wake", 11, 18, 1),
        ("Duke-Wake", 11, 18, 1),
        ("GT-UNC", 11, 18, 1),
        ("Duke-GT", 11, 18, 1),
        ("Clemson-UNC", 2, 2, 1),
        ("Duke-UNC", 11, 11, 1),
        ("Duke-UNC", 18, 18, 1),
    }
    letters = {
        1: "Clemson:H FSU:H GT:H UNC:AH Wake:B",
        11: "Duke:A",
        16: "Duke:B",
        17: "Wake:A",
        18: "Clemson:BH Duke:H FSU:AH Maryland:BH NCSU:AH Wake:H",
    }
    for number in ROUNDS:
        given = sorted(
            f"{team}:{''.join(sorted(choices))}"
            for (team, other), choices in data.allowed.items()
            if other == number
        )
        assert " ".join(given) == letters.get(number, "")
