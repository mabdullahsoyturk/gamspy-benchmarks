"""Generalized pooling: choose pools and pipes, and blend feeds into products.

A quality of a pool times a flow is not convex. We first solve a linear relaxation,
where each quality is in one of several small intervals. It chooses the network and
gives a bound for the cost. Then we find the best flows in this network.
"""

import sys

import gamspy as gp

from minlplib.generalized_pooling.data_loader import Data, load


def build_models(data: Data, intervals: int = 8) -> tuple[gp.Model, gp.Model]:
    """Return the relaxation and the exact model. They share most equations."""
    m = gp.Container()
    feeds, pools, products = data.feeds, data.pools, data.products
    links = data.links.set_index(["start", "end"])

    # Sets
    n = gp.Set(
        m,
        "n",
        records=[*feeds.index, *pools.index, *products.index],
        description="feeds, pools and products",
    )
    to = gp.Alias(m, "to_node", n)
    i = gp.Set(m, "i", domain=n, records=feeds.index, description="feeds")
    p = gp.Set(m, "p", domain=n, records=pools.index, description="pools")
    j = gp.Set(m, "j", domain=n, records=products.index, description="products")
    link = gp.Set(
        m, "link", domain=[n, to], records=list(links.index), description="pipes"
    )
    k = gp.Set(m, "k", records=data.highest.columns, description="qualities")
    g = gp.Set(
        m, "g", records=range(1, intervals + 1), description="intervals of a quality"
    )

    # Parameters
    def of_link(name: str, description: str) -> gp.Parameter:
        return gp.Parameter(
            m,
            f"link_{name}",
            domain=[n, to],
            records=links[name],
            description=description,
        )

    unit_cost = of_link("cost", "for each unit of flow")
    build_cost = of_link("fixed_cost", "if the pipe is built")
    least_flow = of_link("least", "if the pipe is built")
    most = gp.Parameter(
        m, "most", domain=n, records=[*feeds["most"].items(), *pools["most"].items()]
    )
    use_cost = gp.Parameter(
        m,
        "use_cost",
        domain=n,
        records=[*feeds["fixed_cost"].items(), *pools["fixed_cost"].items()],
        description="if the feed or pool is used",
    )
    pool_cost = gp.Parameter(
        m, "pool_cost", domain=n, records=pools["cost"], description="for each unit"
    )
    price = gp.Parameter(m, "price", domain=n, records=products["price"])
    demand = gp.Parameter(m, "demand", domain=n, records=products["amount"])

    def table(name: str, records) -> gp.Parameter:
        return gp.Parameter(m, name, domain=[n, k], records=records, uels_on_axes=True)

    feed_quality = table("feed_quality", data.feed_quality)
    keep = table("keep", 1 - data.removal)
    lowest = table("lowest", data.lowest)
    highest = table("highest", data.highest)
    max_flow = gp.Parameter(m, "max_flow", domain=[n, to])
    max_flow[link[n, to]] = gp.math.Min(
        most[n], gp.math.Min(most[to] + demand[to], gp.Sum(j, demand[j]))
    )

    # Variables
    flow = gp.Variable(m, "flow", type="positive", domain=[n, to])
    build = gp.Variable(
        m,
        "build",
        type="binary",
        domain=[n, to],
        description="1 if the pipe is built",
    )
    use = gp.Variable(
        m,
        "use",
        type="binary",
        domain=n,
        description="1 if the feed or pool is used",
    )
    quality = gp.Variable(
        m, "quality", type="positive", domain=[n, k], description="after a pool"
    )
    load_ = gp.Variable(
        m,
        "load",
        type="positive",
        domain=[n, to, k],
        description="quality of a pool times the flow out of it",
    )

    # Equations of both models
    leaves = gp.Sum(link[n, to], flow[n, to])
    arrives = gp.Sum(link[to, n], flow[to, n])
    load_arrives = gp.Sum(
        link[to, n], feed_quality[to, k] * flow[to, n] + load_[to, n, k].where[p[to]]
    )
    capacity = gp.Equation(m, "capacity", domain=n, description="of feeds and pools")
    capacity[n].where[i[n] | p[n]] = leaves <= most[n] * use[n]
    balance = gp.Equation(m, "balance", domain=n, description="flows of a pool")
    balance[p[n]] = arrives == leaves
    treat = gp.Equation(
        m, "treat", domain=[n, k], description="a pool removes a part of the load"
    )
    treat[p[n], k] = gp.Sum(link[n, to], load_[n, to, k]) == keep[n, k] * load_arrives
    meet_demand = gp.Equation(m, "meet_demand", domain=n)
    meet_demand[j[n]] = arrives == demand[n]
    not_too_low = gp.Equation(m, "not_too_low", domain=[n, k])
    not_too_low[j[n], k] = load_arrives >= lowest[n, k] * demand[n]
    not_too_high = gp.Equation(m, "not_too_high", domain=[n, k])
    not_too_high[j[n], k] = load_arrives <= highest[n, k] * demand[n]
    pipe_low = gp.Equation(m, "pipe_low", domain=[n, to])
    pipe_low[link[n, to]] = flow[n, to] >= least_flow[n, to] * build[n, to]
    pipe_high = gp.Equation(m, "pipe_high", domain=[n, to])
    pipe_high[link[n, to]] = flow[n, to] <= max_flow[n, to] * build[n, to]
    shared = m.getEquations()

    # The exact model
    mix = gp.Equation(
        m, "mix", domain=[n, to, k], description="load of each flow out of a pool"
    )
    mix[link[p[n], to], k] = load_[n, to, k] == quality[n, k] * flow[n, to]

    # The relaxation: the interval of a quality limits the load of each flow
    in_interval = gp.Variable(m, "in_interval", type="binary", domain=[n, k, g])
    flow_part = gp.Variable(
        m,
        "flow_part",
        type="positive",
        domain=[n, to, k, g],
        description="the flow if the quality is in the interval, and 0 otherwise",
    )
    quality_part = gp.Variable(
        m,
        "quality_part",
        type="positive",
        domain=[n, k, g],
        description="the quality if it is in the interval, and 0 otherwise",
    )
    # Mixing never leaves the range of the feeds, but pools can lower a quality.
    smallest = gp.Parameter(
        m,
        "smallest",
        domain=k,
        records=data.feed_quality.min() * (data.removal.max() == 0),
    )
    largest = gp.Parameter(m, "largest", domain=[n, k])
    largest[p[n], k] = keep[n, k] * gp.Smax(i, feed_quality[i, k])
    # With a growth of 2, the intervals are smaller where the quality is low.
    width = largest[n, k] - smallest[k]
    start = gp.Parameter(m, "start", domain=[n, k, g])
    start[p[n], k, g] = smallest[k] + width * gp.math.power(
        (g.ord - 1) / intervals, data.growth
    )
    end = gp.Parameter(m, "end_", domain=[n, k, g])
    end[p[n], k, g] = smallest[k] + width * gp.math.power(
        g.ord / intervals, data.growth
    )
    pick = gp.Equation(m, "pick", domain=[n, k], description="one interval")
    pick[p[n], k] = gp.Sum(g, in_interval[n, k, g]) == use[n]
    split_flow = gp.Equation(m, "split_flow", domain=[n, to, k])
    split_flow[link[p[n], to], k] = gp.Sum(g, flow_part[n, to, k, g]) == flow[n, to]
    part_high = gp.Equation(m, "part_high", domain=[n, k, g])
    part_high[p[n], k, g] = (
        gp.Sum(link[n, to], flow_part[n, to, k, g]) <= most[n] * in_interval[n, k, g]
    )
    after_start = gp.Equation(m, "after_start", domain=[n, k, g])
    after_start[p[n], k, g] = (
        quality_part[n, k, g] >= start[n, k, g] * in_interval[n, k, g]
    )
    before_end = gp.Equation(m, "before_end", domain=[n, k, g])
    before_end[p[n], k, g] = (
        quality_part[n, k, g] <= end[n, k, g] * in_interval[n, k, g]
    )

    def bound(side: gp.Parameter, other_part: bool) -> gp.Expression:
        """Return the load at one end of the interval."""
        term = side[n, k, g] * flow_part[n, to, k, g]
        if other_part:
            term += max_flow[n, to] * (
                quality_part[n, k, g] - side[n, k, g] * in_interval[n, k, g]
            )
        return gp.Sum(g, term)

    low_1, low_2, high_1, high_2 = (
        gp.Equation(m, name, domain=[n, to, k])
        for name in ("low_1", "low_2", "high_1", "high_2")
    )
    pipes = link[p[n], to]
    low_1[pipes, k] = load_[n, to, k] >= bound(start, False)
    low_2[pipes, k] = load_[n, to, k] >= bound(end, True)
    high_1[pipes, k] = load_[n, to, k] <= bound(end, False)
    high_2[pipes, k] = load_[n, to, k] <= bound(start, True)

    # Objective of both models
    cost = (
        gp.Sum(link[n, to], unit_cost[n, to] * flow[n, to])
        + gp.Sum(link[n, to], build_cost[n, to] * build[n, to])
        + gp.Sum(n, use_cost[n] * use[n])
        + gp.Sum(link[p[n], to], pool_cost[n] * flow[n, to])
        - gp.Sum(j, price[j] * demand[j])
    )
    relaxation = gp.Model(
        m,
        "relaxation",
        equations=[x for x in m.getEquations() if x.name != "mix"],
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=cost,
    )
    exact = gp.Model(
        m,
        "generalized_pooling",
        equations=[*shared, mix],
        problem=gp.Problem.RMINLP,
        sense=gp.Sense.MIN,
        objective=cost,
    )
    return relaxation, exact


def solve(relaxation: gp.Model, exact: gp.Model) -> float:
    """Solve both models, and return the lower bound for the cost."""
    options = gp.Options(relative_optimality_gap=1e-6, threads=4)
    relaxation.solve(solver="CPLEX", options=options)
    m = exact.container
    n, to, k, g = m["n"], m["to_node"], m["k"], m["g"]
    build, use = m["build"], m["use"]
    build.fx[n, to] = gp.math.Round(build.l[n, to])
    use.fx[n] = gp.math.Round(use.l[n])
    m["quality"].l[n, k] = gp.Sum(g, m["quality_part"].l[n, k, g])
    exact.solve(solver="CONOPT")
    return relaxation.objective_estimation


def main() -> None:
    relaxation, exact = build_models(load(*sys.argv[1:]))
    bound = solve(relaxation, exact)

    if exact.status != gp.ModelStatus.OptimalLocal:
        sys.exit(f"No solution found: {exact.status.name}")

    print(f"Cost: {exact.objective_value:,.4f}, and at least {bound:,.4f}")
    for (start, end), flow in exact.container["flow"].toDict().items():
        if flow > 1e-6:
            print(f"{start} to {end}: {flow:.2f}")


if __name__ == "__main__":
    main()
