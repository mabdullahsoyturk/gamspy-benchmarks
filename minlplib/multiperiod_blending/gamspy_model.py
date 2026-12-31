"""Multiperiod blending: mix supplies in tanks and sell the mixtures with a profit."""

import sys

import gamspy as gp

from minlplib.multiperiod_blending.data_loader import Data, load

# In the first step, a tank sends out eighths of its content.
PARTS = 8
# Seconds for each of the two steps. Large instances stop with the best plan so far.
TIME_LIMIT = 600


def build_models(data: Data) -> tuple[gp.Model, gp.Model]:
    """Return the full model, and a linear one with only a few outflows to choose."""
    m = gp.Container()
    supplies, tanks = list(data.price.index), list(data.capacity.index)
    products = list(data.revenue.index)
    pipes = data.pipes
    ends = ["start", "end"]

    # Sets
    n = gp.Set(m, "n", records=[*supplies, *tanks, *products], description="nodes")
    k = gp.Alias(m, "k", n)
    s = gp.Set(m, "s", domain=n, records=supplies, description="supplies")
    b = gp.Set(m, "b", domain=n, records=tanks, description="blending tanks")
    d = gp.Set(m, "d", domain=n, records=products, description="products")
    t = gp.Set(m, "t", records=data.periods, description="periods")
    a = gp.Set(
        m,
        "a",
        records=sorted(set(data.quality["property"])),
        description="properties",
    )
    pipe = gp.Set(m, "pipe", domain=[n, n], records=pipes[ends], description="pipes")
    o = gp.Set(
        m,
        "o",
        records=[f"part-{number}" for number in range(1, PARTS + 1)],
        description="possible outflows",
    )

    # Parameters
    def pipe_parameter(name: str, description: str) -> gp.Parameter:
        return gp.Parameter(
            m,
            name,
            domain=[n, n],
            records=pipes[[*ends, name]],
            description=description,
        )

    least = pipe_parameter("least", "flow if the pipe is used")
    most = pipe_parameter("most", "flow if the pipe is used")
    fixed_cost = pipe_parameter("fixed_cost", "for a period with flow")
    unit_cost = pipe_parameter("unit_cost", "for a unit of flow")
    capacity = gp.Parameter(
        m, "capacity", domain=n, records=data.capacity, description="of a tank"
    )
    supply = gp.Parameter(
        m, "supply", domain=[n, t], records=data.supply, description="that arrives"
    )
    quality = gp.Parameter(
        m, "quality", domain=[n, a], records=data.quality, description="of a supply"
    )
    price = gp.Parameter(
        m, "price", domain=n, records=data.price, description="of a supply"
    )
    revenue = gp.Parameter(
        m, "revenue", domain=n, records=data.revenue, description="of a product"
    )
    limits, sales = data.limits, data.sales
    least_quality, most_quality = (
        gp.Parameter(
            m,
            f"{column}_quality",
            domain=[a, n],
            records=limits[["property", "product", column]],
            description="of a product",
        )
        for column in ("least", "most")
    )
    least_sales, most_sales = (
        gp.Parameter(
            m,
            f"{column}_sales",
            domain=[n, t],
            records=sales[["product", "period", column]],
            description="of a product",
        )
        for column in ("least", "most")
    )

    # Variables
    flow = gp.Variable(
        m, "flow", type="positive", domain=[n, n, t], description="through a pipe"
    )
    use = gp.Variable(
        m, "use", type="binary", domain=[n, n, t], description="1 if there is flow"
    )
    fill = gp.Variable(
        m,
        "fill",
        type="binary",
        domain=[n, t],
        description="1 if the tank can be filled, 0 if it can be emptied",
    )
    content = gp.Variable(
        m,
        "content",
        type="positive",
        domain=[n, n, t],
        description="amount of a supply in a tank after the period",
    )
    part_flow = gp.Variable(
        m,
        "part_flow",
        type="positive",
        domain=[n, n, n, t],
        description="amount of a supply in the flow from a tank",
    )
    share = gp.Variable(
        m,
        "share",
        type="positive",
        domain=[n, n, t],
        description="part of the content that leaves the tank through the pipe",
    )
    share.up[n, k, t] = 1

    # Equations
    e = gp.Alias(m, "e", n)
    inside = pipe[b, k]
    use_least = gp.Equation(
        m, "use_least", domain=[n, k, t], description="flow is not low"
    )
    use_least[pipe[n, k], t] = flow[n, k, t] >= least[n, k] * use[n, k, t]
    use_most = gp.Equation(
        m, "use_most", domain=[n, k, t], description="no flow if not used"
    )
    use_most[pipe[n, k], t] = flow[n, k, t] <= most[n, k] * use[n, k, t]
    fill_first = gp.Equation(
        m, "fill_first", domain=[n, k, t], description="flow into a tank"
    )
    fill_first[n, k, t].where[pipe[n, k] & b[k]] = use[n, k, t] <= fill[k, t]
    empty_then = gp.Equation(
        m, "empty_then", domain=[n, k, t], description="flow from a tank"
    )
    empty_then[n, k, t].where[pipe[n, k] & b[n]] = use[n, k, t] <= 1 - fill[n, t]
    no_waiting = gp.Equation(
        m, "no_waiting", domain=[n, t], description="supply leaves at once"
    )
    no_waiting[s, t] = gp.Sum(pipe[s, k], flow[s, k, t]) == supply[s, t]
    sell_least = gp.Equation(m, "sell_least", domain=[n, t], description="sold amount")
    sell_least[d, t] = gp.Sum(pipe[n, d], flow[n, d, t]) >= least_sales[d, t]
    sell_most = gp.Equation(m, "sell_most", domain=[n, t], description="sold amount")
    sell_most[d, t] = gp.Sum(pipe[n, d], flow[n, d, t]) <= most_sales[d, t]
    parts = gp.Equation(
        m, "parts", domain=[n, k, t], description="flow is all its supplies"
    )
    parts[n, k, t].where[pipe[n, k] & b[n]] = flow[n, k, t] == gp.Sum(
        s, part_flow[s, n, k, t]
    )
    fits = gp.Equation(m, "fits", domain=[n, t], description="content fits in the tank")
    fits[b, t] = gp.Sum(s, content[s, b, t]) <= capacity[b]
    balance = gp.Equation(
        m, "balance", domain=[n, n, t], description="content of a tank"
    )
    balance[s, b, t] = content[s, b, t] == content[s, b, t.lag(1)] + flow[
        s, b, t
    ].where[pipe[s, b]] + gp.Sum(
        pipe[e, b].where[~s[e]], part_flow[s, e, b, t]
    ) - gp.Sum(pipe[b, k], part_flow[s, b, k, t])
    quality_least = gp.Equation(
        m, "quality_least", domain=[a, n, n, t], description="of a product"
    )
    quality_least[a, b, d, t].where[pipe[b, d]] = (
        gp.Sum(s, (quality[s, a] - least_quality[a, d]) * part_flow[s, b, d, t]) >= 0
    )
    quality_most = gp.Equation(
        m, "quality_most", domain=[a, n, n, t], description="of a product"
    )
    quality_most[a, b, d, t].where[pipe[b, d]] = (
        gp.Sum(s, (quality[s, a] - most_quality[a, d]) * part_flow[s, b, d, t]) <= 0
    )
    linear = m.getEquations()

    # All supplies in a tank leave it with the same share, because they are mixed.
    mixed = gp.Equation(
        m, "mixed", domain=[n, n, n, t], description="same share for all"
    )
    mixed[s, b, k, t].where[inside] = (
        part_flow[s, b, k, t] == share[b, k, t] * content[s, b, t.lag(1)]
    )

    # The same with only a few shares to choose
    choose = gp.Variable(
        m, "choose", type="binary", domain=[n, n, t, o], description="1 for this share"
    )
    leaves = gp.Variable(
        m,
        "leaves",
        type="positive",
        domain=[n, n, n, t, o],
        description="content if this share is chosen",
    )
    one_share = gp.Equation(
        m, "one_share", domain=[n, n, t], description="one share if used"
    )
    one_share[b, k, t].where[inside] = gp.Sum(o, choose[b, k, t, o]) == use[b, k, t]
    chosen_flow = gp.Equation(
        m, "chosen_flow", domain=[n, n, n, t], description="flow for the share"
    )
    chosen_flow[s, b, k, t].where[inside] = part_flow[s, b, k, t] == gp.Sum(
        o, gp.Ord(o) / PARTS * leaves[s, b, k, t, o]
    )
    not_chosen = gp.Equation(
        m, "not_chosen", domain=[n, n, n, t, o], description="0 for other shares"
    )
    not_chosen[s, b, k, t, o].where[inside] = (
        leaves[s, b, k, t, o] <= capacity[b] * choose[b, k, t, o]
    )
    all_leaves = gp.Sum(o, leaves[s, b, k, t, o])
    not_more = gp.Equation(
        m, "not_more", domain=[n, n, n, t], description="at most the content"
    )
    not_more[s, b, k, t].where[inside] = all_leaves <= content[s, b, t.lag(1)]
    not_less = gp.Equation(
        m, "not_less", domain=[n, n, n, t], description="the content if used"
    )
    not_less[s, b, k, t].where[inside] = all_leaves >= content[
        s, b, t.lag(1)
    ] - capacity[b] * (1 - use[b, k, t])

    # Objective
    value = revenue[k].where[d[k]] - price[n].where[s[n]] - unit_cost[n, k]
    profit = gp.Sum(
        [pipe[n, k], t], value * flow[n, k, t] - fixed_cost[n, k] * use[n, k, t]
    )
    full = gp.Model(
        m,
        "multiperiod_blending",
        equations=[*linear, mixed],
        problem=gp.Problem.MIQCP,
        sense=gp.Sense.MAX,
        objective=profit,
    )
    simple = gp.Model(
        m,
        "blending_with_few_shares",
        equations=[*linear, one_share, chosen_flow, not_chosen, not_more, not_less],
        problem=gp.Problem.MIP,
        sense=gp.Sense.MAX,
        objective=profit,
    )
    return full, simple


def solve(full: gp.Model, simple: gp.Model) -> None:
    """Find a plan with the linear model, and improve it with the full model.

    The second step keeps the pipes that are used in each period, and the shares are
    free.
    """
    options = gp.Options(relative_optimality_gap=1e-6, time_limit=TIME_LIMIT)
    simple.solve(solver="CPLEX", options=options)
    if simple.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No plan found: {simple.status.name}")
    m = full.container
    n, k, t, b, o = (m[name] for name in "nktbo")
    share, choose, use, fill = (m[name] for name in ("share", "choose", "use", "fill"))
    share.l[b, k, t] = gp.Sum(o, gp.Ord(o) / PARTS * choose.l[b, k, t, o])
    use.fx[n, k, t] = gp.math.Round(use.l[n, k, t])
    fill.fx[n, t] = gp.math.Round(fill.l[n, t])
    full.solve(solver="SBB", options=options)


def main() -> None:
    full, simple = build_models(load(*sys.argv[1:2]))
    solve(full, simple)

    if full.status not in (
        gp.ModelStatus.OptimalLocal,
        gp.ModelStatus.Integer,
        gp.ModelStatus.OptimalGlobal,
    ):
        sys.exit(f"No solution found: {full.status.name}")

    print(f"Profit: {full.objective_value:,.4f}")
    flows = full.container["flow"].toDict()
    for period in full.container["t"].toList():
        moves = [
            f"{start} to {end}: {amount:.1f}"
            for (start, end, time), amount in flows.items()
            if time == period and amount > 1e-6
        ]
        print(f"{period}: {', '.join(moves)}")


if __name__ == "__main__":
    main()
