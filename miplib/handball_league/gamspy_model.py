"""Make the schedule of a handball league, with few games in busy arenas."""

import sys

import gamspy as gp
import pandas as pd

from miplib.handball_league.data_loader import Data, load

BREAKS = (0, *range(9, 20, 2))


def get_venues() -> pd.DataFrame:
    """Return where the team of each place plays in rounds 1 to 20.

    Places 1 to 7 are for one division. The team of place 1 has no game in round 1, the
    one of place 2 in round 2, and so on. Places 8 to 14 are the same for the other
    division. A team plays at home and away in turns. After a break in round 9, the
    games in rounds 9 and 10 are both at home, or both away. Break 0 means no break.
    """
    rows = []
    for place in range(1, 15):
        bye = (place - 1) % 7 + 1
        for late in BREAKS:
            at_home = (bye % 2 == 1) == (place <= 7)
            for number in range(1, 21):
                if number == bye:
                    continue
                rows.append((place, late, "home" if at_home else "away", number))
                if number != late:
                    at_home = not at_home
    return pd.DataFrame(rows, columns=["place", "break", "venue", "round"])


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    teams = [f"t{team}" for team in range(1, len(data.no_arena) + 1)]
    pairs = {f"e{number}": pair for number, pair in enumerate(data.pairs, start=1)}
    # The last 13 rounds have the games of the 13 rounds before, in reverse.
    derbies = {
        f"g{number}": (41 - when if when > 20 else when, rivals)
        for number, (when, rivals) in enumerate(data.derbies, start=1)
    }

    # Sets
    p = gp.Set(m, "p", records=range(1, 21), description="rounds")
    n = gp.Set(m, "n", records=range(1, 34), description="all rounds, with the last 13")
    reverse = gp.Set(
        m,
        "reverse",
        domain=[p, n],
        records=[(when, 41 - when) for when in range(8, 21)],
        description="rounds with the same games",
    )
    early = gp.Set(
        m, "early", domain=p, records=range(1, 8), description="rounds in the divisions"
    )
    t = gp.Set(m, "t", records=teams, description="teams")
    first = gp.Set(
        m,
        "first",
        domain=t,
        records=[f"t{team}" for team in sorted(data.divisions[0])],
        description="teams of the first division",
    )
    r = gp.Set(m, "r", records=range(1, 15), description="places in the schedule")
    s = gp.Alias(m, "s", r)
    low = gp.Set(m, "low", domain=r, records=range(1, 8), description="places 1 to 7")
    same = gp.Set(m, "same", domain=[r, s], description="places of the same division")
    same[r, s] = (r.ord != s.ord) & ((low[r] & low[s]) | (~low[r] & ~low[s]))
    game = gp.Set(m, "game", domain=[r, s, p], description="possible games")
    game[r, s, p] = (r.ord != s.ord) & (same[r, s] | ~early[p])
    b = gp.Set(m, "b", records=BREAKS, description="breaks")
    real = gp.Set(m, "real", domain=b, records=BREAKS[1:], description="not 0")
    v = gp.Set(m, "v", records=["home", "away"], description="venues")
    at = gp.Set(
        m,
        "at",
        domain=[r, b, v, p],
        records=get_venues(),
        description="venue of the place in the round, with this break",
    )
    e = gp.Set(m, "e", records=list(pairs), description="pairs of teams")
    partner = gp.Set(
        m,
        "partner",
        domain=[e, t],
        records=[(name, f"t{team}") for name, pair in pairs.items() for team in pair],
        description="teams of the pair",
    )
    g = gp.Set(m, "g", records=list(derbies), description="derbies")
    rival = gp.Set(
        m,
        "rival",
        domain=[g, t],
        records=[
            (name, f"t{team}")
            for name, (_, rivals) in derbies.items()
            for team in sorted(rivals)
        ],
        description="teams of the derby",
    )
    derby_round = gp.Set(
        m,
        "derby_round",
        domain=[g, p],
        records=[(name, when) for name, (when, _) in derbies.items()],
        description="round of the derby",
    )

    # Parameters
    busy = gp.Parameter(
        m,
        "busy",
        domain=[t, n],
        records=data.no_arena,
        description="1 if the arena of the team is busy in the round",
    )
    clashes = gp.Parameter(
        m, "clashes", domain=[t, r, b], description="home games in a busy arena"
    )
    clashes[t, r, b] = gp.Sum(
        gp.Domain(p, n).where[
            (at[r, b, "home", p] & (n.val == p.val))
            | (at[r, b, "away", p] & reverse[p, n])
        ],
        busy[t, n],
    )

    # Variables
    play = gp.Variable(
        m,
        "play",
        type="binary",
        domain=[r, s, p],
        description="1 if the team of place r is at home against the one of place s",
    )
    choose = gp.Variable(
        m,
        "choose",
        type="binary",
        domain=[t, r, b],
        description="1 if the team has this place and this break",
    )
    neighbors = gp.Variable(
        m,
        "neighbors",
        type="binary",
        domain=[r, b],
        description="1 if places r and r + 1 have this break",
    )
    neighbors.fx[r, b].where[(r.ord == 7) | (r.ord == 14)] = 0
    near = gp.Variable(
        m,
        "near",
        type="binary",
        domain=[e, r, b],
        description="1 if the pair has places r and r + 1 and this break",
    )
    near.fx[e, r, b].where[(r.ord == 7) | (r.ord == 14) | ~real[b]] = 0
    low_first = gp.Variable(
        m,
        "low_first",
        type="binary",
        description="1 if the first division has places 1 to 7",
    )
    met = gp.Variable(
        m,
        "met",
        type="binary",
        domain=[g, r, s],
        description="1 if rivals of the derby have these places and play",
    )

    # Equations
    one_place = gp.Equation(m, "one_place", domain=t, description="one place")
    one_place[t] = gp.Sum([r, b], choose[t, r, b]) == 1
    one_team = gp.Equation(m, "one_team", domain=r, description="one team")
    one_team[r] = gp.Sum([t, b], choose[t, r, b]) == 1
    # Then the other division has the other places.
    divide = gp.Equation(
        m, "divide", domain=t, description="places of the first division"
    )
    divide[first[t]] = gp.Sum([low[r], b], choose[t, r, b]) == low_first
    home = gp.Equation(m, "home", domain=[r, p], description="home games")
    home[r, p] = gp.Sum(game[r, s, p], play[r, s, p]) == gp.Sum(
        gp.Domain(t, b).where[at[r, b, "home", p]], choose[t, r, b]
    )
    away = gp.Equation(m, "away", domain=[r, p], description="away games")
    away[r, p] = gp.Sum(game[s, r, p], play[s, r, p]) == gp.Sum(
        gp.Domain(t, b).where[at[r, b, "away", p]], choose[t, r, b]
    )
    early_game = gp.Equation(
        m, "early_game", domain=[r, s], description="one early game in the division"
    )
    early_game[same[r, s]].where[r.ord < s.ord] = (
        gp.Sum(early[p], play[r, s, p] + play[s, r, p]) == 1
    )
    both_venues = gp.Equation(
        m, "both_venues", domain=[r, s], description="one of the two games is at home"
    )
    both_venues[same[r, s]] = gp.Sum(p, play[r, s, p]) == 1
    other_game = gp.Equation(
        m, "other_game", domain=[r, s], description="one game with the other division"
    )
    other_game[r, s].where[low[r] & ~low[s]] = (
        gp.Sum(p.where[~early[p]], play[r, s, p] + play[s, r, p]) == 1
    )
    two_breaks = gp.Equation(
        m, "two_breaks", domain=[r, b], description="neighbors have the same break"
    )
    two_breaks[r, real[b]] = (
        gp.Sum(t, choose[t, r, b]) == neighbors[r, b] + neighbors[r.lag(1), b]
    )
    one_pair = gp.Equation(
        m, "one_pair", domain=b, description="one pair of places with each break"
    )
    one_pair[real[b]] = gp.Sum(r, neighbors[r, b]) == 1
    no_break = gp.Equation(
        m, "no_break", description="one team without a break in each division"
    )
    no_break[...] = gp.Sum([t, low[r]], choose[t, r, "0"]) == 1
    together = gp.Equation(
        m, "together", domain=[e, r, b], description="the teams of a pair are neighbors"
    )
    together[e, r, b] = gp.Sum(partner[e, t], choose[t, r, b]) == (
        near[e, r, b] + near[e, r.lag(1), b]
    )
    derby_places = gp.Equation(
        m, "derby_places", domain=[g, r], description="a rival has the place"
    )
    derby_places[g, r] = gp.Sum(s, met[g, r, s] + met[g, s, r]) <= gp.Sum(
        [rival[g, t], b], choose[t, r, b]
    )
    derby_game = gp.Equation(
        m, "derby_game", domain=[g, r, s], description="the rivals play in this round"
    )
    derby_game[g, r, s] = met[g, r, s] <= gp.Sum(
        p.where[derby_round[g, p] & game[r, s, p]], play[r, s, p]
    )
    derby = gp.Equation(m, "derby", domain=g, description="games between rivals")
    # With four rivals, all of them play against each other, which is two games.
    derby[g] = gp.Sum([r, s], met[g, r, s]) >= gp.math.floor(gp.Sum(rival[g, t], 1) / 2)

    return gp.Model(
        m,
        "handball_league",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum([t, r, b], clashes[t, r, b] * choose[t, r, b]),
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The best value is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def get_schedule(model: gp.Model) -> pd.DataFrame:
    """Return the opponent of each team in all 33 rounds, negative for away games."""
    m = model.container
    choose, play = m["choose"].records, m["play"].records
    chosen = choose[choose["level"] > 0.5]
    team = {place: int(name[1:]) for name, place in chosen[["t", "r"]].to_numpy()}
    schedule = pd.DataFrame(0, index=sorted(team.values()), columns=range(1, 34))
    for host, guest, number in play[play["level"] > 0.5].iloc[:, :3].to_numpy():
        one, two, when = team[host], team[guest], int(number)
        schedule.loc[one, when], schedule.loc[two, when] = two, -one
        if when > 7:
            schedule.loc[one, 41 - when], schedule.loc[two, 41 - when] = -two, one
    return schedule


def main(name: str = "handball14") -> None:
    model = build_model(load(name))
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Home games in a busy arena: {model.objective_value:.0f}")
    print(f"Lower bound: {model.objective_estimation:.1f}")
    print("Opponent in each round (negative for away games, 0 for no game):")
    print(get_schedule(model).to_string())


if __name__ == "__main__":
    main(*sys.argv[1:])
