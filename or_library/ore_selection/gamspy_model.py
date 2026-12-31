"""Ore selection: choose how to process each block of a mine, with a limited risk."""

import sys

import gamspy as gp

from or_library.ore_selection.data_loader import Data, load

# The model counts money in thousands of dollars, to keep the numbers small.
THOUSAND = 1000


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    grades, options = data.grades, data.options

    # Sets
    b = gp.Set(m, "b", records=grades["block"].unique(), description="blocks")
    k = gp.Set(m, "k", records=options["option"], description="processing options")
    s = gp.Set(m, "s", records=grades["simulation"].unique(), description="simulations")

    # Parameters
    recovery = gp.Parameter(
        m,
        "recovery",
        domain=k,
        records=options[["option", "recovery"]],
        description="share of the gold that an option recovers",
    )
    cost = gp.Parameter(
        m,
        "cost",
        domain=k,
        records=options.assign(cost=options["cost"] * data.weight / THOUSAND)[
            ["option", "cost"]
        ],
        description="cost to mine and process a block",
    )
    value = gp.Parameter(
        m,
        "value",
        domain=[s, b],
        records=grades.assign(
            grade=grades["grade"] * data.price * data.weight / THOUSAND
        ),
        description="value of all gold in a block",
    )
    target = data.target / THOUSAND

    # Variables
    choose = gp.Variable(
        m,
        "choose",
        type="binary",
        domain=[b, k],
        description="1 if block b is processed with option k",
    )
    recovered = gp.Variable(
        m, "recovered", domain=b, description="share of the gold that is recovered"
    )
    total_cost = gp.Variable(m, "total_cost", description="cost of all blocks")
    payoff = gp.Variable(m, "payoff", domain=s, description="payoff in a simulation")
    shortfall = gp.Variable(
        m,
        "shortfall",
        type="positive",
        domain=s,
        description="missing payoff if the target isn't reached",
    )

    # Equations
    choose_one = gp.Equation(
        m, "choose_one", domain=b, description="one option for each block"
    )
    choose_one[b] = gp.Sum(k, choose[b, k]) == 1
    define_recovered = gp.Equation(
        m, "define_recovered", domain=b, description="share of the chosen option"
    )
    define_recovered[b] = recovered[b] == gp.Sum(k, recovery[k] * choose[b, k])
    define_cost = gp.Equation(m, "define_cost", description="cost of all blocks")
    define_cost[...] = total_cost == gp.Sum([b, k], cost[k] * choose[b, k])
    define_payoff = gp.Equation(
        m, "define_payoff", domain=s, description="payoff in a simulation"
    )
    define_payoff[s] = payoff[s] == gp.Sum(b, value[s, b] * recovered[b]) - total_cost
    define_shortfall = gp.Equation(
        m, "define_shortfall", domain=s, description="missing payoff"
    )
    define_shortfall[s] = shortfall[s] >= target - payoff[s]

    # Both weights add up to 1. Every simulation is equally likely.
    risk_weight = data.risk_factor / (1 + data.risk_factor)
    share = 1 / grades["simulation"].nunique()
    mean_payoff = THOUSAND * share * gp.Sum(s, payoff[s])
    risk = THOUSAND**2 * share * gp.Sum(s, gp.math.sqr(shortfall[s]))
    return gp.Model(
        m,
        "selection",
        equations=m.getEquations(),
        problem="MIQCP",
        sense="max",
        objective=(1 - risk_weight) * mean_payoff - risk_weight * risk,
    )


def get_choices(model: gp.Model) -> dict[int, str]:
    """Return the processing option of each block."""
    choose = model.container["choose"].toDict()
    return {int(b): k for (b, k), value in choose.items() if value > 0.5}


def main(name: str = "osp1-0.01") -> None:
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    payoffs = [THOUSAND * v for v in model.container["payoff"].toDict().values()]
    print(f"{name}: objective {model.objective_value:.2f}")
    print(f"  mean payoff: {sum(payoffs) / len(payoffs):.0f} dollars")
    missed = sum(payoff < data.target for payoff in payoffs)
    print(f"  target missed in {missed} of {len(payoffs)} simulations")
    choices = list(get_choices(model).values())
    for option in data.options["option"]:
        print(f"  {option}: {choices.count(option)} blocks")


if __name__ == "__main__":
    main(*sys.argv[1:])
