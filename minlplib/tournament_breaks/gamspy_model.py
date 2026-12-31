"""Tournament breaks: decide who plays at home so that teams mostly take turns."""

import sys

import gamspy as gp

from minlplib.tournament_breaks.data_loader import Data, load

# The number of breaks is even, so a gap below 2 is enough.
OPTIONS = gp.Options(relative_optimality_gap=0, absolute_optimality_gap=1.99)


def find_cut(data: Data, breaks: int) -> int:
    """Return the value of the maximum cut problem that MINLPLib has instead.

    Its graph has a node for each game. Two games in a row of a team are an edge. The
    weight is -1 if the team has the lower number in only one of the games, else 1.
    """
    lower = data.games["team"] < data.games["opponent"]
    table = lower.groupby([data.games["team"], data.games["round"]]).first().unstack()
    negative = int((table.iloc[:, 1:].to_numpy() != table.iloc[:, :-1]).sum().sum())
    return data.teams * (data.teams - 2) - breaks - negative


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    games = data.games.assign(round=[f"round-{r}" for r in data.games["round"]])

    # Sets
    i = gp.Set(m, "i", records=range(1, data.teams + 1), description="teams")
    j = gp.Alias(m, "j", i)
    r = gp.Set(
        m,
        "r",
        records=[f"round-{number}" for number in range(1, data.teams)],
        description="rounds",
    )
    game = gp.Set(
        m,
        "game",
        domain=[i, j, r],
        records=games[["team", "opponent", "round"]],
        description="these teams play in this round",
    )

    # Variables
    home = gp.Variable(
        m,
        "home",
        type="binary",
        domain=[i, r],
        description="1 if the team plays at home",
    )
    is_break = gp.Variable(
        m,
        "is_break",
        type="positive",
        domain=[i, r],
        description="1 for a break, if the next game is at the same kind of place",
    )
    # Swapping all places doesn't change the breaks.
    home.fx[i, r].where[(gp.Ord(i) == 1) & (gp.Ord(r) == 1)] = 1

    # Equations
    one_home = gp.Equation(
        m, "one_home", domain=[i, j, r], description="one of two teams plays at home"
    )
    one_home[i, j, r].where[game[i, j, r] & (gp.Ord(i) < gp.Ord(j))] = (
        home[i, r] + home[j, r] == 1
    )
    two_home = gp.Equation(
        m, "two_home", domain=[i, r], description="two home games are a break"
    )
    two_home[i, r].where[~r.last] = (
        is_break[i, r] >= home[i, r] + home[i, r.lead(1)] - 1
    )
    two_away = gp.Equation(
        m, "two_away", domain=[i, r], description="two away games are a break"
    )
    two_away[i, r].where[~r.last] = (
        is_break[i, r] >= 1 - home[i, r] - home[i, r.lead(1)]
    )

    # Objective
    return gp.Model(
        m,
        "tournament_breaks",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(gp.Domain(i, r).where[~r.last], is_break[i, r]),
    )


def main() -> None:
    data = load(*sys.argv[1:2])
    model = build_model(data)
    model.solve(options=OPTIONS)

    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    breaks = round(model.objective_value)
    print(f"Breaks: {breaks}")
    print(f"Maximum cut, as on MINLPLib: {find_cut(data, breaks)}")
    print("Home (H) or away (A) in each round:")
    places: dict[str, str] = {}
    for (team, _), value in model.container["home"].toDict().items():
        places[team] = places.get(team, "") + ("H" if value > 0.5 else "A")
    for team, row in places.items():
        print(f"team {team:>2}: {row}")


if __name__ == "__main__":
    main()
