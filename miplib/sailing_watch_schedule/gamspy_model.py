"""Give the sailors as many watches as possible, with breaks and all pairs together."""

import sys
from itertools import combinations

import gamspy as gp
import numpy as np
import pandas as pd

from miplib.sailing_watch_schedule.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    """Build the model that decides for each watch who is in it."""
    m = gp.Container()

    # Sets
    i = gp.Set(
        m,
        "i",
        records=[f"sailor-{n}" for n in range(1, data.sailors + 1)],
        description="sailors",
    )
    j = gp.Alias(m, "j", alias_with=i)
    t = gp.Set(
        m,
        "t",
        records=[f"watch-{n}" for n in range(1, data.watches + 1)],
        description="watches",
    )
    u = gp.Alias(m, "u", alias_with=t)
    couple = gp.Set(m, "couple", domain=[i, j], description="each two sailors")
    couple[i, j] = gp.Ord(i) < gp.Ord(j)
    window = gp.Set(
        m, "window", domain=[t, u], description="u is in the time that starts with t"
    )
    # After the last watch, the schedule starts again.
    window[t, u] = gp.math.mod(gp.Ord(u) - gp.Ord(t) + data.watches, data.watches) < (
        data.window
    )

    # Variables
    work = gp.Variable(
        m,
        "work",
        type="binary",
        domain=[i, t],
        description="1 if the sailor is in this watch",
    )
    together = gp.Variable(
        m,
        "together",
        type="binary",
        domain=[i, j, t],
        description="1 only if both sailors are in this watch",
    )
    count = gp.Variable(
        m, "count", type="integer", description="number of watches of each sailor"
    )

    # Equations
    enough = gp.Equation(m, "enough", domain=t, description="least sailors")
    enough[t] = gp.Sum(i, work[i, t]) >= data.least
    not_more = gp.Equation(m, "not_more", domain=t, description="most sailors")
    not_more[t] = gp.Sum(i, work[i, t]) <= data.most
    equal = gp.Equation(m, "equal", domain=i, description="same number for everybody")
    equal[i] = gp.Sum(t, work[i, t]) == count
    pause = gp.Equation(
        m, "pause", domain=[i, t], description="not two watches in a row"
    )
    pause[i, t] = work[i, t] + work[i, t.lead(1, "circular")] <= 1
    rest = gp.Equation(m, "rest", domain=[i, t], description="few watches in this time")
    rest[i, t] = gp.Sum(window[t, u], work[i, u]) <= data.busy
    both = gp.Equation(m, "both", domain=[i, j, t], description="meaning of together")
    both[couple[i, j], t] = 2 * together[i, j, t] <= work[i, t] + work[j, t]
    meet = gp.Equation(
        m, "meet", domain=[i, j], description="each two share at least one watch"
    )
    meet[couple[i, j]] = gp.Sum(t, together[i, j, t]) >= 1

    return gp.Model(
        m,
        "sailing_watch_schedule",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MAX,
        objective=count,
    )


def get_rows(data: Data, count: int) -> np.ndarray:
    """Return all rows of the schedule that a sailor with this many watches can have.

    A row has one column for each watch, with 1 if the sailor is in it.
    """
    # Start with rows that have their first watch at 0, and move them later.
    starts = [(0,)]
    for _ in range(count - 1):
        starts = [
            (*row, new) for row in starts for new in range(row[-1] + 2, data.watches)
        ]
        # These watches are too close together.
        starts = [
            row
            for row in starts
            if len(row) <= data.busy or row[-1] - row[-1 - data.busy] >= data.window
        ]
    rows = np.zeros((len(starts), data.watches), dtype=int)
    for number, row in enumerate(starts):
        rows[number, list(row)] = 1
    rows = np.vstack([np.roll(rows, shift, axis=1) for shift in range(data.watches)])
    rows = np.unique(rows, axis=0)
    # Check the breaks again, because the schedule starts again after its end.
    in_window = sum(np.roll(rows, -shift, axis=1) for shift in range(data.window))
    in_two = rows + np.roll(rows, -1, axis=1)
    return rows[(in_window <= data.busy).all(axis=1) & (in_two <= 1).all(axis=1)]


def build_row_model(data: Data, count: int) -> gp.Model:
    """Build the model that chooses a whole row of the schedule for each sailor."""
    m = gp.Container()
    rows = get_rows(data, count)
    share = rows @ rows.T

    # Sets
    r = gp.Set(m, "r", records=range(len(rows)), description="possible rows")
    s = gp.Alias(m, "s", alias_with=r)
    t = gp.Set(m, "t", records=range(data.watches), description="watches")
    has = gp.Set(
        m,
        "has",
        domain=[r, t],
        records=pd.DataFrame(np.argwhere(rows)),
        description="this watch is in the row",
    )
    never = gp.Set(
        m,
        "never",
        domain=[r, s],
        records=pd.DataFrame(np.argwhere(share == 0)),
        description="two rows have no watch in common",
    )

    # Variables
    choose = gp.Variable(
        m,
        "choose",
        type="integer",
        domain=r,
        description="number of sailors with this row",
    )
    choose.up[r] = data.sailors
    use = gp.Variable(
        m, "use", type="binary", domain=r, description="1 if a sailor has this row"
    )

    # Equations
    everybody = gp.Equation(m, "everybody", description="each sailor has a row")
    everybody[...] = gp.Sum(r, choose[r]) == data.sailors
    enough = gp.Equation(m, "enough", domain=t, description="least sailors")
    enough[t] = gp.Sum(has[r, t], choose[r]) >= data.least
    not_more = gp.Equation(m, "not_more", domain=t, description="most sailors")
    not_more[t] = gp.Sum(has[r, t], choose[r]) <= data.most
    used = gp.Equation(m, "used", domain=r, description="meaning of use")
    used[r] = choose[r] <= data.sailors * use[r]
    meet = gp.Equation(
        m, "meet", domain=r, description="the other rows share a watch with this one"
    )
    meet[r] = gp.Sum(never[r, s], choose[s]) <= data.sailors * (1 - use[r])

    return gp.Model(
        m,
        "rows",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.FEASIBILITY,
    )


def solve(data: Data) -> tuple[gp.Model, int]:
    """Return the solved first model and a proven upper bound."""
    model = build_model(data)
    # The number of watches is an integer. Stop when at most one more is possible.
    options = gp.Options(absolute_optimality_gap=1, relative_optimality_gap=0)
    model.solve(solver="CPLEX", options=options)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No schedule found: {model.status.name}")

    bound = int(model.objective_estimation + 1e-6)
    while bound > round(model.objective_value):
        rows = build_row_model(data, bound)
        rows.solve(solver="CPLEX")
        if rows.status != gp.ModelStatus.IntegerInfeasible:
            break
        bound -= 1
    return model, bound


def get_schedule(model: gp.Model) -> np.ndarray:
    """Return a row for each sailor, with 1 for each watch."""
    return model.container["work"].toDense().round().astype(int)


def main() -> None:
    model, bound = solve(load())
    print(f"{model.objective_value:.0f} watches for everybody, at most {bound}")
    schedule = get_schedule(model)
    for number, row in enumerate(schedule, start=1):
        print(f"sailor-{number} {''.join('*' if work else '-' for work in row)}")
    pairs = combinations(schedule, 2)
    print(f"Fewest watches of a pair: {min((one * two).sum() for one, two in pairs)}")


if __name__ == "__main__":
    main()
