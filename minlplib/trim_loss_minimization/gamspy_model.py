"""Trim loss minimization: cut ordered paper rolls from as few large rolls as possible.

There are two formulations. The first one finds the patterns itself and is nonconvex.
The second one chooses from a list of all patterns and is linear.
"""

import sys

import gamspy as gp
import pandas as pd

from minlplib.trim_loss_minimization.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    """Build the model that decides what each pattern looks like."""
    m = gp.Container()
    products = data.products.index

    # Sets
    i = gp.Set(m, "i", records=products, description="products")
    j = gp.Set(m, "j", records=data.setup_cost.index, description="patterns")

    # Parameters
    width = gp.Parameter(
        m, "width", domain=i, records=data.products["width"], description="of a roll"
    )
    ordered = gp.Parameter(
        m, "ordered", domain=i, records=data.products["ordered"], description="rolls"
    )
    setup_cost = gp.Parameter(
        m, "setup_cost", domain=j, records=data.setup_cost, description="of a pattern"
    )

    # Variables
    cut = gp.Variable(
        m,
        "cut",
        type="integer",
        domain=[i, j],
        description="rolls of product i in pattern j",
    )
    repeats = gp.Variable(
        m,
        "repeats",
        type="integer",
        domain=j,
        description="large rolls that are cut with pattern j",
    )
    use = gp.Variable(
        m, "use", type="binary", domain=j, description="1 if pattern j is used"
    )
    cut.up[i, j] = data.most_rolls

    # Equations
    meet = gp.Equation(m, "meet", domain=i, description="all orders are met")
    meet[i] = gp.Sum(j, repeats[j] * cut[i, j]) >= ordered[i]
    fit = gp.Equation(m, "fit", domain=j, description="a pattern fits on a large roll")
    fit[j] = gp.Sum(i, width[i] * cut[i, j]) <= data.raw_width
    waste = gp.Equation(m, "waste", domain=j, description="not too much is left over")
    waste[j] = gp.Sum(i, width[i] * cut[i, j]) >= data.raw_width - data.most_waste
    knives = gp.Equation(m, "knives", domain=j, description="rolls in a pattern")
    knives[j] = gp.Sum(i, cut[i, j]) <= data.most_rolls
    only_used = gp.Equation(
        m, "only_used", domain=j, description="only used patterns are cut"
    )
    only_used[j] = repeats[j] <= data.most_repeats * use[j]

    return gp.Model(
        m,
        "trim_loss",
        equations=m.getEquations(),
        problem=gp.Problem.MIQCP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(j, repeats[j] + setup_cost[j] * use[j]),
    )


def list_patterns(data: Data) -> pd.DataFrame:
    """Return all patterns, one in each row, with a column for each product."""
    patterns = [()]
    for _ in data.products.index:
        patterns = [
            (*pattern, count)
            for pattern in patterns
            for count in range(data.most_rolls - sum(pattern) + 1)
        ]
    table = pd.DataFrame(patterns, columns=data.products.index)
    used_width = table @ data.products["width"]
    fits = used_width.between(data.raw_width - data.most_waste, data.raw_width)
    return table[fits].reset_index(drop=True)


def build_pattern_model(data: Data) -> gp.Model:
    """Build the linear model that chooses from a list of all patterns."""
    m = gp.Container()
    products = data.products.index
    patterns = list_patterns(data)

    # Sets
    i = gp.Set(m, "i", records=products, description="products")
    p = gp.Set(m, "p", records=patterns.index, description="possible patterns")
    j = gp.Set(m, "j", records=data.setup_cost.index, description="numbers of patterns")

    # Parameters
    ordered = gp.Parameter(
        m, "ordered", domain=i, records=data.products["ordered"], description="rolls"
    )
    setup_cost = gp.Parameter(
        m, "setup_cost", domain=j, records=data.setup_cost, description="of a pattern"
    )
    rolls = gp.Parameter(
        m,
        "rolls",
        domain=[p, i],
        records=patterns,
        uels_on_axes=True,
        description="rolls of product i in pattern p",
    )

    # Variables
    repeats = gp.Variable(
        m,
        "repeats",
        type="integer",
        domain=p,
        description="large rolls that are cut with pattern p",
    )
    choose = gp.Variable(
        m,
        "choose",
        type="integer",
        domain=p,
        description="how often pattern p is set up",
    )
    use = gp.Variable(
        m, "use", type="binary", domain=j, description="1 if there is a j-th setup"
    )

    # Equations
    meet = gp.Equation(m, "meet", domain=i, description="all orders are met")
    meet[i] = gp.Sum(p, rolls[p, i] * repeats[p]) >= ordered[i]
    only_chosen = gp.Equation(
        m, "only_chosen", domain=p, description="only chosen patterns are cut"
    )
    only_chosen[p] = repeats[p] <= data.most_repeats * choose[p]
    count = gp.Equation(m, "count", description="number of setups")
    count[...] = gp.Sum(p, choose[p]) == gp.Sum(j, use[j])

    return gp.Model(
        m,
        "trim_loss_patterns",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(p, repeats[p]) + gp.Sum(j, setup_cost[j] * use[j]),
    )


def main() -> None:
    name = sys.argv[1] if len(sys.argv) > 1 else "tln4"
    data = load(name)
    model = build_pattern_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"Cost: {model.objective_value:.1f}")
    patterns = list_patterns(data)
    for number, repeats in model.container["repeats"].toDict().items():
        if repeats > 0.5:
            pattern = patterns.loc[int(number)]
            cut = [f"{count} x {name}" for name, count in pattern.items() if count]
            print(f"{repeats:.0f} large rolls with", ", ".join(cut))


if __name__ == "__main__":
    main()
