import gamspy as gp
import pytest

from common.reference import Published
from minlplib.tournament_breaks.data_loader import load
from minlplib.tournament_breaks.gamspy_model import OPTIONS, build_model, find_cut


@pytest.mark.parametrize("teams", [6, 8, 10, 12, 14, 16])
def test_schedules(teams: int):
    """Each team plays once in each round and once against each other team."""
    games = load(f"sporttournament{teams:02}").games
    table = games.pivot(index="team", columns="round", values="opponent")
    assert table.shape == (teams, teams - 1)
    for team, row in table.iterrows():
        assert set(row) == set(range(1, teams + 1)) - {team}
    for team, number, opponent in games.itertuples(index=False):
        assert table.loc[opponent, number] == team


@pytest.mark.parametrize(
    ("teams", "breaks", "cut"),
    [(6, 4, 12), (8, 8, 24), (10, 12, 44), (12, 16, 68), (14, 24, 96), (16, 30, 130)],
)
def test_tournament_breaks(teams: int, breaks: int, cut: int):
    name = f"sporttournament{teams:02}"
    data = load(name)
    model = build_model(data)
    model.solve(options=OPTIONS)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    # The number of breaks is even, so this proves that nothing is better.
    assert model.objective_estimation > model.objective_value - 2
    published = Published(cut, f"MINLPLib, {name}", integer=True)
    assert published.matches(find_cut(data, round(model.objective_value)))

    # Count the breaks in the solution.
    values = model.container["home"].toDict()
    home = {
        (int(team), int(number.removeprefix("round-"))): value > 0.5
        for (team, number), value in values.items()
    }
    for team, number, opponent in data.games.itertuples(index=False):
        assert home[team, number] != home[opponent, number]
    count = sum(
        home[team, number] == home[team, number + 1]
        for team in range(1, teams + 1)
        for number in range(1, teams - 1)
    )
    assert count == breaks
