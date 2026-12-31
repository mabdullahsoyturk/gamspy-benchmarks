"""Control a discussion so that many voters have the desired opinion in the end."""

import sys

import gamspy as gp

from miplib.opinion_control.data_loader import Data, load

# Opinions that are less than this outside of a limit aren't allowed. Otherwise, errors
# of rounding could decide who listens to whom.
MARGIN = 1e-5


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    radius, outside = data.radius, data.radius + MARGIN

    # Sets
    t = gp.Set(m, "t", records=range(data.rounds + 1), description="times")
    now = gp.Set(
        m,
        "now",
        domain=t,
        records=range(data.rounds),
        description="times of the rounds",
    )
    end = gp.Set(
        m, "end", domain=t, records=[data.rounds], description="time after all rounds"
    )
    i = gp.Set(
        m, "i", records=range(1, len(data.start) + 1), description="voters in order"
    )
    j, u, w = gp.Alias(m, "j", i), gp.Alias(m, "u", i), gp.Alias(m, "w", i)
    c = gp.Set(
        m,
        "c",
        domain=[i, u, w],
        description="voter i can listen to exactly the voters from u to w",
    )
    c[i, u, w] = (u.ord <= i.ord) & (i.ord <= w.ord)

    # Parameters
    start = gp.Parameter(
        m,
        "start",
        domain=i,
        records=list(enumerate(data.start, start=1)),
        description="first opinions",
    )
    size = gp.Parameter(m, "size", domain=[u, w], description="voters from u to w")
    size[u, w].where[u.ord <= w.ord] = w.ord - u.ord + 1

    # Variables
    control = gp.Variable(
        m, "control", type="positive", domain=t, description="opinion of the campaign"
    )
    control.up[t] = 1
    opinion = gp.Variable(
        m, "opinion", type="positive", domain=[i, t], description="opinion of the voter"
    )
    opinion.up[i, t] = 1
    opinion.fx[i, "0"] = start[i]
    listen = gp.Variable(
        m,
        "listen",
        type="binary",
        domain=[i, u, w, t],
        description="1 if voter i listens to the voters from u to w",
    )
    near = gp.Variable(
        m,
        "near",
        type="binary",
        domain=[i, j, t],
        description="1 if voters i and j listen to each other",
    )
    follow = gp.Variable(
        m,
        "follow",
        type="binary",
        domain=[i, t],
        description="1 if the voter listens to the campaign",
    )
    above = gp.Variable(
        m,
        "above",
        type="binary",
        domain=[i, t],
        description="1 if the campaign is too far above the voter",
    )
    below = gp.Variable(
        m,
        "below",
        type="binary",
        domain=[i, t],
        description="1 if the campaign is too far below the voter",
    )
    push = gp.Variable(
        m,
        "push",
        domain=[i, t],
        description="next opinion minus the one of the campaign, or 0",
    )
    push.lo[i, t] = -2 * radius
    push.up[i, t] = 2 * radius
    convinced = gp.Variable(
        m,
        "convinced",
        type="binary",
        domain=i,
        description="1 if the voter has a desired opinion in the end",
    )

    # Equations
    one_group = gp.Equation(m, "one_group", domain=[i, t], description="one group")
    one_group[i, now[t]] = gp.Sum(c[i, u, w], listen[i, u, w, t]) == 1
    up_to = gp.Equation(
        m, "up_to", domain=[i, j, t], description="voter i listens to a later voter j"
    )
    up_to[i, j, now[t]].where[i.ord < j.ord] = near[i, j, t] == gp.Sum(
        c[i, u, w].where[w.ord >= j.ord], listen[i, u, w, t]
    )
    down_to = gp.Equation(
        m, "down_to", domain=[i, j, t], description="voter j listens to voter i"
    )
    down_to[i, j, now[t]].where[i.ord < j.ord] = near[i, j, t] == gp.Sum(
        c[j, u, w].where[u.ord <= i.ord], listen[j, u, w, t]
    )
    is_near = gp.Equation(
        m, "is_near", domain=[i, j, t], description="voters i and j are near"
    )
    is_near[i, j, now[t]].where[i.ord < j.ord] = opinion[j, t] - opinion[
        i, t
    ] <= radius + (1 - radius) * (1 - near[i, j, t])
    is_far = gp.Equation(
        m, "is_far", domain=[i, j, t], description="voters i and j are far"
    )
    is_far[i, j, now[t]].where[i.ord < j.ord] = opinion[j, t] - opinion[
        i, t
    ] >= outside * (1 - near[i, j, t])
    one_side = gp.Equation(
        m, "one_side", domain=[i, t], description="where the campaign is"
    )
    one_side[i, now[t]] = follow[i, t] + above[i, t] + below[i, t] == 1
    not_above = gp.Equation(
        m, "not_above", domain=[i, t], description="the campaign isn't too far above"
    )
    not_above[i, now[t]] = (
        control[t] - opinion[i, t] <= radius + (1 - radius) * above[i, t]
    )
    not_below = gp.Equation(
        m, "not_below", domain=[i, t], description="the campaign isn't too far below"
    )
    not_below[i, now[t]] = (
        opinion[i, t] - control[t] <= radius + (1 - radius) * below[i, t]
    )
    is_above = gp.Equation(
        m, "is_above", domain=[i, t], description="the campaign is too far above"
    )
    is_above[i, now[t]] = control[t] - opinion[i, t] >= outside - (1 + outside) * (
        1 - above[i, t]
    )
    is_below = gp.Equation(
        m, "is_below", domain=[i, t], description="the campaign is too far below"
    )
    is_below[i, now[t]] = opinion[i, t] - control[t] >= outside - (1 + outside) * (
        1 - below[i, t]
    )
    push_most = gp.Equation(
        m, "push_most", domain=[i, t], description="no push without listening"
    )
    push_most[i, now[t]] = push[i, t] <= 2 * radius * follow[i, t]
    push_least = gp.Equation(
        m, "push_least", domain=[i, t], description="no push without listening"
    )
    push_least[i, now[t]] = push[i, t] >= -2 * radius * follow[i, t]
    push_high = gp.Equation(
        m, "push_high", domain=[i, t], description="push of the campaign"
    )
    push_high[i, now[t]] = (
        opinion[i, t.lead(1)] - control[t] - push[i, t] <= 1 - follow[i, t]
    )
    push_low = gp.Equation(
        m, "push_low", domain=[i, t], description="push of the campaign"
    )
    push_low[i, now[t]] = opinion[i, t.lead(1)] - control[t] - push[i, t] >= -(
        1 - follow[i, t]
    )
    mean_high = gp.Equation(
        m, "mean_high", domain=[i, u, w, t], description="the next opinion is the mean"
    )
    mean_high[c[i, u, w], now[t]] = size[u, w] * opinion[i, t.lead(1)] + push[
        i, t
    ] - gp.Sum(j.where[(j.ord >= u.ord) & (j.ord <= w.ord)], opinion[j, t]) <= (
        size[u, w] + 2 * radius
    ) * (1 - listen[i, u, w, t])
    mean_low = gp.Equation(
        m, "mean_low", domain=[i, u, w, t], description="the next opinion is the mean"
    )
    mean_low[c[i, u, w], now[t]] = size[u, w] * opinion[i, t.lead(1)] + push[
        i, t
    ] - gp.Sum(j.where[(j.ord >= u.ord) & (j.ord <= w.ord)], opinion[j, t]) >= -(
        size[u, w] + 2 * radius
    ) * (1 - listen[i, u, w, t])
    order = gp.Equation(
        m, "order", domain=[i, t], description="voters keep their order"
    )
    order[i, t].where[i.ord > 1] = opinion[i.lag(1), t] <= opinion[i, t]
    lowest, highest = data.target
    target_low = gp.Equation(
        m, "target_low", domain=[i, t], description="convinced voters aren't below"
    )
    target_low[i, end[t]] = opinion[i, t] >= lowest * convinced[i]
    target_high = gp.Equation(
        m, "target_high", domain=[i, t], description="convinced voters aren't above"
    )
    target_high[i, end[t]] = opinion[i, t] <= highest + (1 - highest) * (
        1 - convinced[i]
    )

    return gp.Model(
        m,
        "opinion_control",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MAX,
        objective=gp.Sum(i, convinced[i]),
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The best value is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    # The margin is small, so the constraints must be exact.
    model.solve(solver="CPLEX", options=options, solver_options={"eprhs": 1e-9})


def simulate(data: Data, controls: list[float]) -> list[list[float]]:
    """Return the opinions of the voters after each round of the discussion.

    Here, half of the margin separates near opinions from far ones.
    """
    limit = data.radius + MARGIN / 2
    history = [data.start]
    for control in controls:
        voices = [*history[-1], control]
        history.append([])
        for own in voices[:-1]:
            heard = [voice for voice in voices if abs(voice - own) < limit]
            history[-1].append(sum(heard) / len(heard))
    return history


def main(rounds: str = "1") -> None:
    data = load(rounds)
    model = build_model(data)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Convinced voters: {model.objective_value:.0f}")
    print(f"Upper bound: {model.objective_estimation:.1f}")
    controls = model.container["control"].toDense()[:-1]
    print(f"Campaign: {', '.join(f'{control:.4f}' for control in controls)}")
    for number, opinions in enumerate(simulate(data, controls)):
        print(f"After round {number}: {' '.join(f'{x:.3f}' for x in opinions)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
