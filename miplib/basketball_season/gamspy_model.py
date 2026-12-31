"""Find a schedule for a basketball season that follows all rules."""

import sys

import gamspy as gp

from miplib.basketball_season.data_loader import (
    MIRROR,
    ROUNDS,
    TEAMS,
    WEEKENDS,
    Data,
    load,
)

# Number of rounds, or weekends, for each rule about games in a row
WINDOWS = {
    "away": (3, 3),
    "home": (3, 3),
    "no_home": (4, 4),
    "no_away": (5, 4),
}


def get_windows() -> list[tuple[str, str, int]]:
    """Return the rounds of each window, as (rule, window, round)."""
    records = []
    for rule, sizes in WINDOWS.items():
        for name, rounds, size in zip("rw", (ROUNDS, WEEKENDS), sizes, strict=True):
            records += [
                (rule, f"{name}{start + 1}", rounds[start + extra])
                for start in range(len(rounds) - size + 1)
                for extra in range(size)
            ]
    return records


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=TEAMS, description="teams")
    j = gp.Alias(m, "j", i)
    t = gp.Set(m, "t", records=ROUNDS, description="rounds")
    r = gp.Alias(m, "r", t)
    weekend = gp.Set(
        m, "weekend", domain=t, records=WEEKENDS, description="rounds on weekends"
    )
    later = gp.Set(
        m,
        "later",
        domain=[t, r],
        records=list(MIRROR.items()) if data.mirror else None,
        description="round r has the games of round t at the other place",
    )
    windows = get_windows()
    k = gp.Set(m, "k", records=list(WINDOWS), description="rules for games in a row")
    w = gp.Set(
        m,
        "w",
        records=list(dict.fromkeys(window for _, window, _ in windows)),
        description="windows",
    )
    within = gp.Set(
        m, "within", domain=[k, w, t], records=windows, description="rounds in a window"
    )
    size = gp.Parameter(m, "size", domain=[k, w], description="rounds in the window")
    size[k, w] = gp.Sum(within[k, w, t], 1)
    no_home = gp.Set(
        m,
        "no_home",
        domain=[i, t],
        records=[key for key, choices in data.allowed.items() if "H" not in choices],
        description="the team has no home game",
    )
    no_away = gp.Set(
        m,
        "no_away",
        domain=[i, t],
        records=[key for key, choices in data.allowed.items() if "A" not in choices],
        description="the team has no game away",
    )
    no_bye = gp.Set(
        m,
        "no_bye",
        domain=[i, t],
        records=[key for key, choices in data.allowed.items() if "B" not in choices],
        description="the team must play",
    )
    strong = gp.Set(
        m, "strong", domain=i, records=list(data.strong), description="strong teams"
    )
    top = gp.Set(
        m,
        "top",
        domain=i,
        records=[*data.strong, *data.third_strong],
        description="the strong teams and one more",
    )
    p = gp.Set(
        m, "p", records=range(1, len(data.popular) + 1), description="popular games"
    )
    of_teams = gp.Set(
        m,
        "of_teams",
        domain=[p, i, j],
        records=[
            (number, *pair)
            for number, (pairs, _, _) in enumerate(data.popular, start=1)
            for one, two in pairs
            for pair in ((one, two), (two, one))
        ],
        description="teams of the popular games",
    )
    in_round = gp.Set(
        m,
        "in_round",
        domain=[p, t],
        records=[
            (number, one)
            for number, (_, rounds, _) in enumerate(data.popular, start=1)
            for one in rounds
        ],
        description="rounds for the popular games",
    )
    fewest = gp.Parameter(
        m,
        "fewest",
        domain=p,
        records=[(n, few) for n, (_, _, few) in enumerate(data.popular, start=1)],
        description="fewest popular games in these rounds",
    )

    # Variables
    play = gp.Variable(
        m,
        "play",
        type="binary",
        domain=[i, j, t],
        description="1 if the team plays at home against the other team",
    )
    play.fx[i, j, t].where[i.sameAs(j) | no_home[i, t] | no_away[j, t]] = 0

    # Equations
    home = gp.Sum(j, play[i, j, t])
    away = gp.Sum(j, play[j, i, t])
    one_game = gp.Equation(
        m, "one_game", domain=[i, t], description="one game in a round"
    )
    one_game[i, t] = home + away <= 1
    all_games = gp.Equation(
        m, "all_games", domain=[i, j], description="each pair plays at both places"
    )
    all_games[i, j].where[~i.sameAs(j)] = gp.Sum(t, play[i, j, t]) == 1
    must_play = gp.Equation(
        m, "must_play", domain=[i, t], description="no bye in this round"
    )
    must_play[no_bye[i, t]] = home + away >= 1

    # Rules for games in a row
    few_away = gp.Equation(
        m, "few_away", domain=[i, w], description="not only games away"
    )
    few_away[i, w].where[size["away", w]] = (
        gp.Sum(within["away", w, t], away) <= size["away", w] - 1
    )
    few_home = gp.Equation(
        m, "few_home", domain=[i, w], description="not only home games"
    )
    few_home[i, w].where[size["home", w]] = (
        gp.Sum(within["home", w, t], home) <= size["home", w] - 1
    )
    some_home = gp.Equation(m, "some_home", domain=[i, w], description="a home game")
    some_home[i, w].where[size["no_home", w]] = (
        gp.Sum(within["no_home", w, t], home) >= 1
    )
    some_away = gp.Equation(m, "some_away", domain=[i, w], description="a game away")
    some_away[i, w].where[size["no_away", w]] = (
        gp.Sum(within["no_away", w, t], away) >= 1
    )

    # Rules that not all instances have
    second_game = gp.Equation(
        m, "second_game", domain=[i, j, t, r], description="order of the second games"
    )
    second_game[i, j, later[t, r]].where[~i.sameAs(j)] = play[i, j, t] == play[j, i, r]
    strong_away = gp.Equation(
        m,
        "strong_away",
        domain=[i, t],
        description="not away against two strong teams in a row",
    )
    strong_away[i, t].where[~strong[i] & ~t.last] = (
        gp.Sum(strong[j], play[j, i, t] + play[j, i, t.lead(1)]) <= 1
    )
    top_games = gp.Equation(
        m,
        "top_games",
        domain=[i, t],
        description="not three games in a row against the best teams",
    )
    top_games[i, t].where[~top[i] & (t.ord <= len(ROUNDS) - 2)] = (
        gp.Sum(
            gp.Domain(j, r).where[top[j] & (r.ord >= t.ord) & (r.ord <= t.ord + 2)],
            play[i, j, r] + play[j, i, r],
        )
        <= 2
    )
    if data.popular:
        popular = gp.Equation(m, "popular", domain=p, description="popular games")
        popular[p] = (
            gp.Sum(
                gp.Domain(i, j, t).where[of_teams[p, i, j] & in_round[p, t]],
                play[i, j, t],
            )
            >= fewest[p]
        )
    if data.fair_weekends:
        good_end = gp.Equation(
            m, "good_end", domain=i, description="not away in both last rounds"
        )
        good_end[i] = gp.Sum(t.where[t.ord > len(ROUNDS) - 2], away) <= 1
        home_weekends = gp.Equation(
            m, "home_weekends", domain=i, description="home games on weekends"
        )
        home_weekends[i] = gp.Sum(weekend[t], home) == 4
        away_weekends = gp.Equation(
            m, "away_weekends", domain=i, description="games away on weekends"
        )
        away_weekends[i] = gp.Sum(weekend[t], away) == 4
        early_weekends = gp.Equation(
            m,
            "early_weekends",
            domain=i,
            description="games away on the first five weekends",
        )
        early_weekends[i] = gp.Sum(weekend[t].where[t.ord <= 10], away) <= 3

    return gp.Model(
        m,
        "basketball_season",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.FEASIBILITY,
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    model.solve(solver="CPLEX", options=gp.Options(time_limit=time_limit))


def get_schedule(model: gp.Model) -> dict[int, list[tuple[str, str]]]:
    """Return the games of each round as pairs of the visitor and the home team."""
    games = model.container["play"].records
    games = games[games["level"] > 0.5].iloc[:, :3].to_numpy().tolist()
    return {
        number: [(away, home) for home, away, t in games if int(t) == number]
        for number in ROUNDS
    }


def main(name: str = "tight5") -> None:
    model = build_model(load(name))
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No schedule found: {model.status.name}")

    for number, games in get_schedule(model).items():
        print(f"Round {number:2}: " + ", ".join(f"{a} at {h}" for a, h in games))


if __name__ == "__main__":
    main(*sys.argv[1:])
