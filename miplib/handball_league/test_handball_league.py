from dataclasses import replace

import gamspy as gp
import numpy as np
import pytest

from common.reference import Proven, Published
from miplib.handball_league.data_loader import Data, load, read_set
from miplib.handball_league.gamspy_model import build_model, get_schedule, solve

pytestmark = pytest.mark.full_license


def check(data: Data, reference: Proven | Published):
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1 + 1e-6
    assert reference.matches(model.objective_value)

    # One row for each team, and one column for each round
    schedule = get_schedule(model).to_numpy()
    assert schedule.shape == (14, 33)
    check_games(data, schedule)
    check_venues(data, schedule)
    at_home = schedule > 0
    assert (at_home & (data.no_arena == 1)).sum() == round(model.objective_value)


def check_games(data: Data, schedule: np.ndarray):
    for team, row in enumerate(schedule, start=1):
        for number, game in enumerate(row):
            assert game == 0 or schedule[abs(game) - 1, number] == -team * np.sign(game)
        division = next(teams for teams in data.divisions if team in teams)
        assert set(abs(row[:7])) == division - {team} | {0}
        everybody = [other for other in range(1, 15) if other != team]
        assert sorted(abs(row[7:20])) == sorted(abs(row[20:])) == everybody
        # Two teams never play at the same venue twice in a row.
        for other in everybody:
            venues = [np.sign(game) for game in row if abs(game) == other]
            assert all(np.diff(venues) != 0)
    for number, rivals in data.derbies:
        games = schedule[[team - 1 for team in rivals], number - 1]
        assert sum(abs(game) in rivals for game in games) >= len(rivals) // 2 * 2


def check_venues(data: Data, schedule: np.ndarray):
    breaks = {}
    for team, row in enumerate(schedule, start=1):
        venues = np.sign(row[:20])
        same = [
            late
            for late in range(1, 20)
            if venues[late - 1] == venues[late] and venues[late] != 0
        ]
        # The round without a game changes nothing in the turns of home and away.
        bye = list(row[:7]).index(0)
        assert bye == 0 or venues[bye - 1] == -venues[bye + 1]
        assert len(same) <= 1
        breaks.setdefault(tuple(same), []).append(team)
    assert sorted(breaks) == [(), (9,), (11,), (13,), (15,), (17,), (19,)]
    for late, (one, two) in breaks.items():
        together = any({one, two} <= division for division in data.divisions)
        assert together == (late != ())
        both_home = (schedule[one - 1] > 0) & (schedule[two - 1] > 0)
        assert late == () or not both_home.any()
    for pair in data.pairs:
        assert any(set(pair) == set(teams) for late, teams in breaks.items() if late)


def test_default_instance():
    check(load(), Published(2, "MIPLIB 2017", integer=True))


@pytest.mark.download
def test_handball3():
    check(load("handball3"), Published(4, "MIPLIB 2017", integer=True))


def test_other_wishes():
    # Nobody can play at home in round 1 or in the last 13 rounds. Each team has six or
    # seven home games there, and three teams have one in round 1.
    no_arena = np.zeros((14, 33), dtype=int)
    no_arena[:, 0] = no_arena[:, 20:] = 1
    data = replace(load(), no_arena=no_arena)
    # A derby in the second half, and only one pair
    data.derbies = [(33, {2, 4, 5, 8}), (3, {1, 3, 6})]
    data.pairs = data.pairs[:1]
    check(data, Proven(6 + 13 * 7, "each round has seven home games", integer=True))


def test_read_set():
    assert read_set({"set": [1, [3, 5], 9]}) == {1, 3, 4, 5, 9}


def test_data():
    data = load()
    assert data.no_arena.shape == (14, 33)
    assert data.no_arena.sum() == 22
    assert data.divisions[0] == {1, 3, 6, 7, 10, 11, 14}
    assert data.divisions[1] == {2, 4, 5, 8, 9, 12, 13}
    assert data.derbies == [(12, {2, 3, 5, 9}), (6, {1, 7, 10}), (11, {11, 12, 13})]
    assert data.pairs == [(3, 10), (9, 12)]
