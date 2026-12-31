"""Crude oil scheduling: move crude oil from ships through tanks to the units.

The schedule is a list of slots. Each slot has some operations, and operations that
can't overlap follow the order of the slots. We first solve the model without the
nonlinear mixing rule. This gives an upper bound for the profit and the operations of
each slot. Then we find the best times and amounts for these operations.
"""

import sys

import gamspy as gp

from minlplib.crude_oil_scheduling.data_loader import Data, load


def build_models(data: Data, slots: int) -> tuple[gp.Model, gp.Model]:
    """Return the linear model and the exact model."""
    m = gp.Container()
    operations, tanks, vessels = data.operations, data.tanks, data.vessels
    properties = data.crudes.columns.drop("value")

    # Sets
    t = gp.Set(m, "t", records=range(1, slots + 1), description="slots")
    t2 = gp.Alias(m, "t2", t)
    t3 = gp.Alias(m, "t3", t)
    v = gp.Set(m, "v", records=operations.index, description="operations")
    w = gp.Alias(m, "w", v)
    r = gp.Set(m, "r", records=tanks.index, description="storage and charging tanks")
    c = gp.Set(m, "c", records=data.crudes.index, description="crudes")
    k = gp.Set(m, "k", records=properties, description="properties of a crude")
    s = gp.Set(m, "s", records=vessels.index, description="vessels")

    def operations_with(name: str, column: str, target: gp.Set) -> gp.Set:
        rows = operations[operations[column].isin(target.toList())]
        return gp.Set(m, name, domain=[v, target], records=list(rows[column].items()))

    unload = operations_with("unload", "start", s)
    fill = operations_with("fill", "end", r)
    leave = operations_with("leave", "start", r)
    charging = data.blends.index
    distill = gp.Set(
        m,
        "distill",
        domain=[v, r],
        records=[x for x in operations["start"].items() if x[1] in charging],
        description="operations from a charging tank to a unit",
    )
    units = operations.loc[operations["start"].isin(charging), "end"]
    u = gp.Set(m, "u", records=units.unique(), description="distillation units")
    feed = gp.Set(m, "feed", domain=[v, u], records=list(units.items()))
    g = gp.Set(
        m,
        "g",
        records=data.groups.keys(),
        description="groups of operations that can't overlap",
    )
    member = gp.Set(
        m,
        "member",
        domain=[g, v],
        records=[(group, x) for group, names in data.groups.items() for x in names],
    )

    # Parameters
    def of(domain: gp.Set, name: str, records) -> gp.Parameter:
        return gp.Parameter(m, name, domain=domain, records=records.dropna())

    max_volume = of(v, "max_volume", operations["max_volume"])
    least_rate = of(v, "least_rate", operations["least_rate"])
    most_rate = of(v, "most_rate", operations["most_rate"])
    least_times = of(v, "least_times", operations["least_times"])
    most_times = of(v, "most_times", operations["most_times"])
    arrival = of(s, "arrival", vessels["arrival"])
    least = of(r, "least", tanks["least"])
    most = of(r, "most", tanks["most"])
    demand = of(r, "demand", data.blends["demand"])
    value = of(c, "value", data.crudes["value"])
    quality = gp.Parameter(
        m, "quality", domain=[c, k], records=data.crudes[properties], uels_on_axes=True
    )
    lowest, highest = (
        gp.Parameter(
            m,
            name,
            domain=[r, k],
            records=data.blends[side + properties].set_axis(properties, axis=1),
            uels_on_axes=True,
        )
        for name, side in (("lowest", "min_"), ("highest", "max_"))
    )
    cargo = gp.Parameter(
        m,
        "cargo",
        domain=[s, c],
        records=vessels.reset_index()[["vessel", "crude", "amount"]],
    )
    first = gp.Parameter(
        m,
        "first",
        domain=[r, c],
        records=tanks.reset_index()[["tank", "crude", "amount"]],
        description="oil in a tank at the start",
    )

    # Variables
    use = gp.Variable(
        m,
        "use",
        type="binary",
        domain=[t, v],
        description="1 if the operation is in the slot",
    )
    begin = gp.Variable(m, "begin", type="positive", domain=[t, v])
    duration = gp.Variable(m, "duration", type="positive", domain=[t, v])
    volume = gp.Variable(
        m, "volume", type="positive", domain=[t, v, c], description="of each crude"
    )
    level = gp.Variable(
        m,
        "level",
        type="positive",
        domain=[t, r, c],
        description="oil in a tank before the slot",
    )
    level.up[t, r, c] = most[r]
    total = gp.Sum(c, volume[t, v, c])

    # Equations: which operations are used
    one_of_group = gp.Equation(m, "one_of_group", domain=[t, g])
    one_of_group[t, g] = gp.Sum(member[g, v], use[t, v]) <= 1
    often_enough = gp.Equation(m, "often_enough", domain=v)
    often_enough[v].where[least_times[v] > 0] = gp.Sum(t, use[t, v]) >= least_times[v]
    not_too_often = gp.Equation(m, "not_too_often", domain=v)
    not_too_often[v].where[most_times[v] > 0] = gp.Sum(t, use[t, v]) <= most_times[v]
    distillations = gp.Equation(m, "distillations")
    distillations[...] = gp.Sum([t, distill[v, r]], use[t, v]) == data.distillations
    first_slot = gp.Equation(
        m, "first_slot", domain=u, description="each unit starts in the first slot"
    )
    first_slot[u] = gp.Sum(feed[v, u], use["1", v]) == 1
    reason = gp.Equation(
        m,
        "reason",
        domain=[t, v],
        description="use the slot before if nothing there prevents it",
    )
    conflict = gp.Set(m, "conflict", domain=[v, w])
    conflict[v, w] = (v.ord != w.ord) & (
        gp.Sum(member[g, v], gp.Number(1).where[member[g, w]]) > 0
    )
    reason[t, v].where[t.ord > 1] = use[t, v] <= gp.Sum(
        conflict[v, w], use[t.lag(1), w]
    )

    # Equations: times
    in_time = gp.Equation(m, "in_time", domain=[t, v])
    in_time[t, v] = begin[t, v] + duration[t, v] <= data.days * use[t, v]
    after_arrival = gp.Equation(m, "after_arrival", domain=[t, v])
    after_arrival[t, v].where[gp.Sum(unload[v, s], 1)] = (
        begin[t, v] >= gp.Sum(unload[v, s], arrival[s]) * use[t, v]
    )
    no_overlap = gp.Equation(m, "no_overlap", domain=[t, t2, g])
    no_overlap[t, t2, g].where[t.ord < t2.ord] = gp.Sum(
        member[g, v],
        begin[t, v]
        + duration[t, v]
        + gp.Sum(t3.where[(t3.ord > t.ord) & (t3.ord < t2.ord)], duration[t3, v]),
    ) <= gp.Sum(member[g, v], begin[t2, v]) + data.days * (
        1 - gp.Sum(member[g, v], use[t2, v])
    )
    no_break = gp.Equation(m, "no_break", domain=u, description="units never stop")
    no_break[u] = gp.Sum([t, feed[v, u]], duration[t, v]) == data.days
    # Vessels unload in the order of their arrival.
    end_of_unloading = gp.Sum([t, unload[v, s]], begin[t, v] + duration[t, v])
    vessel_order = gp.Equation(m, "vessel_order", domain=s)
    vessel_order[s].where[~s.last] = end_of_unloading <= gp.Sum(
        [t, unload[v, s.lead(1)]], begin[t, v]
    )
    vessel_slots = gp.Equation(m, "vessel_slots", domain=[t, s])
    vessel_slots[t, s].where[~s.last] = gp.Sum(
        [t2, unload[v, s]], use[t2, v].where[t2.ord < t.ord]
    ) >= gp.Sum([t2, unload[v, s.lead(1)]], use[t2, v].where[t2.ord <= t.ord])

    # Equations: amounts
    max_total = gp.Equation(m, "max_total", domain=[t, v])
    max_total[t, v] = total <= max_volume[v] * use[t, v]
    slow = gp.Equation(m, "slow", domain=[t, v])
    slow[t, v] = total >= least_rate[v] * duration[t, v]
    fast = gp.Equation(m, "fast", domain=[t, v])
    fast[t, v] = total <= most_rate[v] * duration[t, v]
    unload_all = gp.Equation(m, "unload_all", domain=[t, v, c])
    unload_all[t, v, c].where[gp.Sum(unload[v, s], 1)] = (
        volume[t, v, c] == gp.Sum(unload[v, s], cargo[s, c]) * use[t, v]
    )
    balance = gp.Equation(m, "balance", domain=[t, r, c])
    balance[t, r, c] = level[t, r, c] == first[r, c].where[t.first] + (
        level[t.lag(1), r, c]
        + gp.Sum(fill[v, r], volume[t.lag(1), v, c])
        - gp.Sum(leave[v, r], volume[t.lag(1), v, c])
    )
    last_level = first[r, c] + gp.Sum(
        t, gp.Sum(fill[v, r], volume[t, v, c]) - gp.Sum(leave[v, r], volume[t, v, c])
    )
    last_amount = gp.Equation(m, "last_amount", domain=[r, c])
    last_amount[r, c] = last_level >= 0
    low, high, last_low, last_high = (
        gp.Equation(m, name, domain=domain)
        for name, domain in (
            ("low", [t, r]),
            ("high", [t, r]),
            ("last_low", r),
            ("last_high", r),
        )
    )
    low[t, r] = gp.Sum(c, level[t, r, c]) >= least[r]
    high[t, r] = gp.Sum(c, level[t, r, c]) <= most[r]
    last_low[r] = gp.Sum(c, last_level) >= least[r]
    last_high[r] = gp.Sum(c, last_level) <= most[r]
    meet_demand = gp.Equation(m, "meet_demand", domain=r)
    meet_demand[r].where[demand[r] > 0] = gp.Sum([t, distill[v, r]], total) == demand[r]
    property_low = gp.Equation(m, "property_low", domain=[t, v, k])
    property_low[t, v, k].where[gp.Sum(distill[v, r], 1)] = (
        gp.Sum(
            c, (quality[c, k] - gp.Sum(distill[v, r], lowest[r, k])) * volume[t, v, c]
        )
        >= 0
    )
    property_high = gp.Equation(m, "property_high", domain=[t, v, k])
    property_high[t, v, k].where[gp.Sum(distill[v, r], 1)] = (
        gp.Sum(
            c, (quality[c, k] - gp.Sum(distill[v, r], highest[r, k])) * volume[t, v, c]
        )
        <= 0
    )
    linear = m.getEquations()

    # The mixing rule: oil that leaves a tank has the same mixture as the tank
    mix = gp.Equation(m, "mix", domain=[t, v, r, c])
    c2 = gp.Alias(m, "c2", c)
    mix[t, leave[v, r], c] = volume[t, v, c] * gp.Sum(c2, level[t, r, c2]) == level[
        t, r, c
    ] * gp.Sum(c2, volume[t, v, c2])

    profit = gp.Sum([t, distill[v, r], c], value[c] * volume[t, v, c])
    relaxation = gp.Model(
        m,
        "relaxation",
        equations=linear,
        problem=gp.Problem.MIP,
        sense=gp.Sense.MAX,
        objective=profit,
    )
    exact = gp.Model(
        m,
        "crude_oil_scheduling",
        equations=[*linear, mix],
        problem=gp.Problem.RMINLP,
        sense=gp.Sense.MAX,
        objective=profit,
    )
    return relaxation, exact


def solve(relaxation: gp.Model, exact: gp.Model) -> float:
    """Solve both models, and return the upper bound for the profit."""
    options = gp.Options(relative_optimality_gap=1e-6, threads=4)
    relaxation.solve(solver="CPLEX", options=options)
    use = exact.container["use"]
    t, v = exact.container["t"], exact.container["v"]
    use.fx[t, v] = gp.math.Round(use.l[t, v])
    # The preprocessor of CONOPT 4.39 crashes on some schedules, so turn it off.
    exact.solve(solver="CONOPT", solver_options={"Flg_Prep": 0})
    return relaxation.objective_estimation


def main() -> None:
    name = sys.argv[1] if len(sys.argv) > 1 else "lee1"
    slots = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    relaxation, exact = build_models(load(name), slots)
    bound = solve(relaxation, exact)

    if exact.status != gp.ModelStatus.OptimalLocal:
        sys.exit(f"No solution found: {exact.status.name}")

    print(f"Profit: {exact.objective_value:.4f}, and at most {bound:.4f}")
    m = exact.container
    begin, duration = m["begin"].toDict(), m["duration"].toDict()
    for (slot, operation), used in m["use"].toDict().items():
        if used > 0.5:
            start = begin[slot, operation]
            end = start + duration[slot, operation]
            print(f"slot {slot}: {operation} from day {start:.2f} to {end:.2f}")


if __name__ == "__main__":
    main()
