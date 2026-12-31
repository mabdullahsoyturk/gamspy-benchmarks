"""Nonsharp distillation: two columns that turn one mixture into two others."""

import sys

import gamspy as gp
import numpy as np
import pandas as pd

from minlplib.nonsharp_distillation.data_loader import Data, load

STARTS = 5


def build_model(data: Data, start: pd.Series | None = None) -> gp.Model:
    """Build the model. The start has the first guess of each composition."""
    m = gp.Container()
    components = list(data.feed.index)
    columns = data.columns
    total = data.feed.sum()

    # Sets
    c = gp.Set(m, "c", records=components, description="components, light ones first")
    i = gp.Set(m, "i", records=columns.index, description="columns")
    h = gp.Alias(m, "h", i)
    s = gp.Set(m, "s", records=["top", "bottom"], description="ends of a column")
    p = gp.Set(m, "p", records=data.products.columns, description="products")
    key = gp.Set(
        m,
        "key",
        domain=[i, s, c],
        records=[(k, "top", row["light_key"]) for k, row in columns.iterrows()]
        + [(k, "bottom", row["heavy_key"]) for k, row in columns.iterrows()],
        description="component that the column sends to this end",
    )
    absent = gp.Set(
        m,
        "absent",
        domain=[i, s, c],
        records=[
            (k, end, component)
            for k, row in columns.iterrows()
            for component in components
            for end, missing in (
                ("top", component > row["heavy_key"]),
                ("bottom", component < row["light_key"]),
            )
            if missing
        ],
        description="component that never reaches this end",
    )
    link = gp.Set(
        m,
        "link",
        domain=[h, s, i],
        records=[
            (columns.index[0], "bottom", columns.index[1]),
            (columns.index[1], "top", columns.index[0]),
        ],
        description="this end of column h can feed column i",
    )

    # Parameters
    share = gp.Parameter(
        m, "share", domain=c, records=data.feed / total, description="of the feed"
    )
    wanted = gp.Parameter(
        m,
        "wanted",
        domain=[c, p],
        records=data.products,
        uels_on_axes=True,
        description="amount of the component in the product",
    )
    fixed_cost = gp.Parameter(
        m, "fixed_cost", domain=i, records=columns["fixed_cost"], description="cost"
    )
    flow_cost = gp.Parameter(
        m,
        "flow_cost",
        domain=[i, c],
        records=pd.DataFrame(
            {k: columns["flow_cost"] + columns[f"cost_{k}"] for k in components}
        ),
        uels_on_axes=True,
        description="cost for an amount of the component",
    )
    recovery_cost = gp.Parameter(
        m,
        "recovery_cost",
        domain=[i, s],
        records=columns[["light_recovery_cost", "heavy_recovery_cost"]].set_axis(
            ["top", "bottom"], axis=1
        ),
        uels_on_axes=True,
        description="cost for a flow and a recovery",
    )

    # Variables
    def flow(name: str, domain: gp.Set | list[gp.Set], description: str) -> gp.Variable:
        variable = gp.Variable(
            m, name, type="positive", domain=domain, description=description
        )
        variable.up[...] = total
        return variable

    use = gp.Variable(
        m, "use", type="binary", domain=i, description="1 if the column is built"
    )
    feed = flow("feed", i, "feed that goes to a column")
    bypass = flow("bypass", p, "feed that goes to a product")
    enter = flow("enter", [i, c], "amount of a component that enters a column")
    leave = flow("leave", [i, s], "flow at an end of a column")
    pass_on = flow("pass_on", [i, s], "flow from there to the other column")
    deliver = flow("deliver", [i, s, p], "flow from there to a product")
    content = gp.Variable(
        m,
        "content",
        type="positive",
        domain=[i, s, c],
        description="part of the component in the flow",
    )
    recovery = gp.Variable(
        m,
        "recovery",
        type="positive",
        domain=[i, s],
        description="part of the key component that reaches this end",
    )
    enter.up[i, c] = share[c] * total
    content.up[i, s, c] = 1
    content.fx[absent[i, s, c]] = 0
    recovery.lo[i, s] = data.least_recovery
    recovery.up[i, s] = 1
    pass_on.fx[i, s].where[~gp.Sum(link[i, s, h], 1)] = 0

    # Start
    use.l[i] = 1
    leave.l[i, s] = total / 4
    content.l[i, s, c] = 1 / len(components)
    if start is not None:
        random = gp.Parameter(m, "random", domain=[i, s, c], records=start)
        content.l[i, s, c].where[~absent[i, s, c]] = random[i, s, c]
        deliver.l[i, s, p] = total / 4 * random[i, s, "A"]
        pass_on.l[i, s].where[gp.Sum(link[i, s, h], 1)] = total / 4 * random[i, s, "B"]
        feed.l[i] = total / 2 * random[i, "top", "C"]

    # Equations
    split_feed = gp.Equation(m, "split_feed", description="the feed is divided")
    split_feed[...] = gp.Sum(i, feed[i]) + gp.Sum(p, bypass[p]) == total
    split = gp.Equation(m, "split", domain=[i, s], description="a flow is divided")
    split[i, s] = leave[i, s] == pass_on[i, s] + gp.Sum(p, deliver[i, s, p])

    mix = gp.Equation(m, "mix", domain=[i, c], description="what enters a column")
    mix[i, c] = enter[i, c] == share[c] * feed[i] + gp.Sum(
        link[h, s, i], content[h, s, c] * pass_on[h, s]
    )
    balance = gp.Equation(
        m, "balance", domain=[i, c], description="what enters also leaves"
    )
    balance[i, c] = enter[i, c] == gp.Sum(s, content[i, s, c] * leave[i, s])
    recover = gp.Equation(
        m, "recover", domain=[i, s, c], description="definition of the recovery"
    )
    recover[key[i, s, c]] = recovery[i, s] * enter[i, c] == (
        content[i, s, c] * leave[i, s]
    )
    whole = gp.Equation(m, "whole", domain=[i, s], description="parts add up to 1")
    whole[i, s] = gp.Sum(c, content[i, s, c]) == 1

    meet = gp.Equation(
        m, "meet", domain=[c, p], description="the products have the right content"
    )
    meet[c, p] = (
        share[c] * bypass[p] + gp.Sum([i, s], content[i, s, c] * deliver[i, s, p])
        == wanted[c, p]
    )
    only_used = gp.Equation(
        m, "only_used", domain=i, description="only a column that is built has a feed"
    )
    only_used[i] = gp.Sum(c, enter[i, c]) <= total * use[i]

    # Objective
    cost = gp.Sum(
        i,
        fixed_cost[i] * use[i]
        + gp.Sum(c, flow_cost[i, c] * enter[i, c])
        + gp.Sum(s, recovery_cost[i, s] * recovery[i, s]) * gp.Sum(c, enter[i, c]),
    )
    return gp.Model(
        m,
        "nonsharp_distillation",
        equations=m.getEquations(),
        problem=gp.Problem.MIQCP,
        sense=gp.Sense.MIN,
        objective=cost,
    )


def choose_starts(data: Data, count: int) -> list[pd.Series]:
    """Choose random starts, always the same ones."""
    random = np.random.default_rng(0)
    names = pd.MultiIndex.from_product(
        [data.columns.index, ["top", "bottom"], data.feed.index]
    )
    return [pd.Series(random.random(len(names)), index=names) for _ in range(count)]


def solve(data: Data, starts: list[pd.Series]) -> gp.Model:
    """Solve the model from each start and return it with the best solution."""
    best = None
    for start in starts:
        model = build_model(data, start)
        model.solve()
        solved = model.status in (
            gp.ModelStatus.Integer,
            gp.ModelStatus.OptimalLocal,
            gp.ModelStatus.OptimalGlobal,
        )
        if solved and (best is None or model.objective_value < best.objective_value):
            best = model
    if best is None:
        sys.exit("No solution found")
    return best


def main() -> None:
    name = sys.argv[1] if len(sys.argv) > 1 else "nous2"
    data = load(name)
    model = solve(data, choose_starts(data, STARTS))

    print(f"Cost: {model.objective_value:.6f}")
    m = model.container
    for title, symbol in (
        ("Feed to a column", "feed"),
        ("Feed to a product", "bypass"),
        ("From one column to the other", "pass_on"),
        ("From a column to a product", "deliver"),
    ):
        print(title)
        for key, amount in m[symbol].toDict().items():
            if amount > 1e-4:
                where = key if isinstance(key, str) else ", ".join(key)
                print(f"  {where}: {amount:.2f}")


if __name__ == "__main__":
    main()
