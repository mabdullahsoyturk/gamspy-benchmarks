"""Lot sizing with product families: when to produce how much of each item.

Usage: python gamspy_model.py [instance] [rounds]
"""

import random
import sys

import gamspy as gp

from miplib.family_lot_sizing.data_loader import Data, load

# Cost of a unit of overtime. The low one makes it easier to find a first plan. The high
# one is for all other solves, so that the final plan has no overtime.
LOW_OVERTIME_COST = 2e4
HIGH_OVERTIME_COST = 1e5
RELAXED = gp.SpecialValues.POSINF  # with this priority, a binary can be fractional


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    t = gp.Set(m, "t", records=data.capacity.index, description="periods")
    s = gp.Alias(m, "s", t)
    i = gp.Set(m, "i", records=data.items.index, description="items")
    k = gp.Set(m, "k", records=data.families.index, description="families")
    of = gp.Set(m, "of", domain=[i, k], records=data.items["family"].items())

    # Parameters
    def column(name: str, domain: gp.Set, table) -> gp.Parameter:
        return gp.Parameter(m, name, domain=domain, records=table)

    demand = gp.Parameter(m, "demand", domain=[i, t], records=data.demand.stack())
    capacity = column("capacity", t, data.capacity)
    item_time = column("item_time", i, data.items["setup_time"])
    item_cost = column("item_cost", i, data.items["setup_cost"])
    holding_cost = column("holding_cost", i, data.items["holding_cost"])
    family_time = column("family_time", k, data.families["setup_time"])
    family_cost = column("family_cost", k, data.families["setup_cost"])

    overtime_cost = gp.Parameter(m, "overtime_cost", records=HIGH_OVERTIME_COST)

    # The periods in which the demand of a period can be produced
    possible = gp.Set(m, "possible", domain=[i, t, s])
    possible[i, t, s] = (demand[i, s] > 0) & (t.ord <= s.ord)

    # Variables
    item_setup = gp.Variable(m, "item_setup", type="binary", domain=[i, t])
    family_setup = gp.Variable(m, "family_setup", type="binary", domain=[k, t])
    share = gp.Variable(m, "share", type="positive", domain=[i, t, s])
    overtime = gp.Variable(m, "overtime", type="positive", domain=t)

    # Equations
    meet_demand = gp.Equation(m, "meet_demand", domain=[i, s])
    meet_demand[i, s].where[demand[i, s] > 0] = (
        gp.Sum(possible[i, t, s], share[i, t, s]) == 1
    )
    need_item_setup = gp.Equation(m, "need_item_setup", domain=[i, t, s])
    need_item_setup[possible[i, t, s]] = share[i, t, s] <= item_setup[i, t]
    need_family_setup = gp.Equation(m, "need_family_setup", domain=[i, k, t])
    need_family_setup[of[i, k], t] = item_setup[i, t] <= family_setup[k, t]
    within_capacity = gp.Equation(m, "within_capacity", domain=t)
    within_capacity[t] = (
        gp.Sum(possible[i, t, s], demand[i, s] * share[i, t, s])
        + gp.Sum(i, item_time[i] * item_setup[i, t])
        + gp.Sum(k, family_time[k] * family_setup[k, t])
        <= capacity[t] + overtime[t]
    )

    holding = gp.Sum(
        possible[i, t, s],
        holding_cost[i] * (s.ord - t.ord) * demand[i, s] * share[i, t, s],
    )
    setups = gp.Sum([i, t], item_cost[i] * item_setup[i, t]) + gp.Sum(
        [k, t], family_cost[k] * family_setup[k, t]
    )
    return gp.Model(
        m,
        "family_lot_sizing",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=holding + setups + overtime_cost * gp.Sum(t, overtime[t]),
    )


def relax_and_fix(model: gp.Model, window: int = 4) -> float:
    """Decide the setups period by period. Return a lower bound for the cost."""
    m = model.container
    i, k, t, of = m["i"], m["k"], m["t"], m["of"]
    item_setup, family_setup = m["item_setup"], m["family_setup"]
    m["overtime_cost"][...] = LOW_OVERTIME_COST
    bound = 0.0
    for start in range(-1, len(t) - window + 1):
        # All setups after the window can be fractional. First solve without a window.
        binary = t.ord <= (start + window if start >= 0 else 0)
        for setup, index in ((item_setup, i), (family_setup, k)):
            setup.prior[index, t] = RELAXED
            setup.prior[index, t].where[binary] = 1
        _solve(model, work=4000, gap=2e-3, start=start >= 0)
        if start <= 0:
            bound = model.objective_estimation

        # Round the setups to get a start for the next solve, and fix the first period
        item_setup.l[i, t] = item_setup.l[i, t] > 0.25
        family_setup.l[k, t] = gp.Smax(of[i, k], item_setup.l[i, t])
        fixed = t.ord <= start + 1
        item_setup.fx[i, t].where[fixed] = item_setup.l[i, t]
        family_setup.fx[k, t].where[fixed] = family_setup.l[k, t]
    m["overtime_cost"][...] = HIGH_OVERTIME_COST
    return bound


def _solve(model: gp.Model, work: int, gap: float, start: bool) -> None:
    """Solve with a limit for the work, so that each run gives the same result."""
    model.solve(
        solver="CPLEX",
        options=gp.Options(relative_optimality_gap=gap, threads=4),
        solver_options={"dettilim": work, "mipstart": int(start)},
    )
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        raise RuntimeError(f"No solution found: {model.status.name}")


def improve(model: gp.Model, rounds: int, families: int = 3, window: int = 7) -> None:
    """Free the setups of some families, or of some periods, and solve again."""
    m = model.container
    i, k, t, of = m["i"], m["k"], m["t"], m["of"]
    item_setup, family_setup = m["item_setup"], m["family_setup"]
    chosen_setups = gp.Set(
        m, "chosen_setups", domain=[k, t], description="setups that can change"
    )
    names, periods = k.toList(), t.toList()
    choice = random.Random(1)
    for number in range(1, rounds + 1):
        if number % 3:
            chosen = choice.sample(names, min(families, len(names)))
            chosen_setups.setRecords(
                [(name, period) for name in chosen for period in periods]
            )
        else:
            start = choice.randint(0, max(0, len(periods) - window))
            some = periods[start : start + window]
            chosen_setups.setRecords(
                [(name, period) for name in names for period in some]
            )

        item_setup.fx[i, t] = gp.math.Round(item_setup.l[i, t])
        family_setup.fx[k, t] = gp.math.Round(family_setup.l[k, t])
        family_setup.lo[chosen_setups] = 0
        family_setup.up[chosen_setups] = 1
        can_change = gp.Sum(of[i, k].where[chosen_setups[k, t]], 1)
        item_setup.lo[i, t].where[can_change] = 0
        item_setup.up[i, t].where[can_change] = 1
        _solve(model, work=6000, gap=1e-4, start=True)


def main() -> None:
    name = sys.argv[1] if len(sys.argv) > 1 else "40_24_10_7"
    rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 30
    model = build_model(load(name))
    bound = relax_and_fix(model)
    overtime = model.container["overtime"].toDense().sum()
    print(f"First plan: {model.objective_value:,.2f}, with {overtime:.2f} overtime")
    print(f"Lower bound: {bound:,.2f}")
    improve(model, rounds)

    m = model.container
    overtime = m["overtime"].toDense().sum()
    print(f"Cost: {model.objective_value:,.2f}, with {overtime:.2f} overtime")
    for (family, period), setup in m["family_setup"].toDict().items():
        if setup > 0.5:
            print(f"{family} in period {period}")


if __name__ == "__main__":
    main()
