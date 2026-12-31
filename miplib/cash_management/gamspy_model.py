"""Cash management: choose the parameters of a cash forecast for each machine.

Usage: python gamspy_model.py [instance] [one_model|by_machine]
"""

import sys

import gamspy as gp

from miplib.cash_management.data_loader import Data, load

STEPS = 10  # x is a multiple of 1/10
MOST_ROUNDS = 30
OVERRUN_COST = 100  # for each unit of cash over the budget, in the master problem


def build_models(data: Data) -> tuple[gp.Model, gp.Model]:
    """Return the model of all machines, and the one that chooses a plan for a machine.

    Both have the same constraints for a machine. The first one has the budget too, and
    the second one pays a price for cash instead.
    """
    m = gp.Container()

    # Sets
    a = gp.Set(m, "a", records=data.most_shortages.index, description="machines")
    d = gp.Set(m, "d", records=data.budget.index, description="days")
    s = gp.Set(m, "s", records=range(STEPS + 1), description="steps of x")
    now = gp.Set(m, "now", domain=a, records=data.most_shortages.index)

    # Parameters
    def column(name: str) -> gp.Parameter:
        records = data.forecast[name]
        return gp.Parameter(m, f"c_{name}", domain=[a, d], records=records)

    c_x, c_y, c_xy, c_u = column("x"), column("y"), column("xy"), column("u")
    constant, largest_shortage = column("constant"), column("largest_shortage")
    most_shortages = gp.Parameter(
        m, "most_shortages", domain=a, records=data.most_shortages
    )
    budget = gp.Parameter(m, "budget", domain=d, records=data.budget)
    price = gp.Parameter(m, "price", domain=d, description="price of cash on a day")

    # Variables
    choose = gp.Variable(m, "choose", type="binary", domain=[a, s])
    y = gp.Variable(m, "y", type="positive", domain=a)
    y.up[a] = 1
    u = gp.Variable(m, "u", type="positive", domain=a)
    chosen_y = gp.Variable(m, "chosen_y", type="positive", domain=[a, s])
    surplus = gp.Variable(m, "surplus", type="positive", domain=[a, d])
    shortage = gp.Variable(m, "shortage", type="positive", domain=[a, d])
    short = gp.Variable(m, "short", type="binary", domain=[a, d])

    # The forecast, with the products x * y as sums over the steps
    x_of_step = s.val / STEPS
    net = surplus[a, d] - shortage[a, d]
    forecast = gp.Equation(m, "forecast", domain=[a, d])
    forecast[now[a], d] = net == (
        c_x[a, d] * gp.Sum(s, x_of_step * choose[a, s])
        + c_y[a, d] * y[a]
        + c_xy[a, d] * gp.Sum(s, x_of_step * chosen_y[a, s])
        + c_u[a, d] * u[a]
        + constant[a, d]
    )

    # One step for each machine. Only the chosen step has y in chosen_y.
    one_step = gp.Equation(m, "one_step", domain=a)
    one_step[now[a]] = gp.Sum(s, choose[a, s]) == 1
    split_y = gp.Equation(m, "split_y", domain=a)
    split_y[now[a]] = gp.Sum(s, chosen_y[a, s]) == y[a]
    only_chosen = gp.Equation(m, "only_chosen", domain=[a, s])
    only_chosen[now[a], s] = chosen_y[a, s] <= choose[a, s]

    # Days with a shortage
    count_shortage = gp.Equation(m, "count_shortage", domain=[a, d])
    count_shortage[now[a], d] = shortage[a, d] <= largest_shortage[a, d] * short[a, d]
    few_shortages = gp.Equation(m, "few_shortages", domain=a)
    few_shortages[now[a]] = gp.Sum(d, short[a, d]) <= most_shortages[a]
    of_machine = m.getEquations()

    within_budget = gp.Equation(m, "within_budget", domain=d)
    within_budget[d] = gp.Sum(now[a], net) <= budget[d]

    difference = gp.Sum([now[a], d], surplus[a, d] + shortage[a, d])
    all_machines = gp.Model(
        m,
        "cash_management",
        equations=[*of_machine, within_budget],
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=difference,
    )
    new_plan = gp.Model(
        m,
        "new_plan",
        equations=of_machine,
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=difference + gp.Sum([now[a], d], price[d] * net),
    )
    return all_machines, new_plan


def build_masters(m: gp.Container) -> tuple[gp.Model, gp.Model]:
    """Return two models that choose from known plans: with mixtures, and without."""
    a, d = m["a"], m["d"]
    r = gp.Set(m, "r", records=range(1, MOST_ROUNDS + 1), description="rounds")
    known = gp.Set(m, "known", domain=r, description="rounds with a plan")
    plan_cost = gp.Parameter(m, "plan_cost", domain=[a, r])
    plan_net = gp.Parameter(m, "plan_net", domain=[a, r, d])

    weight = gp.Variable(m, "weight", type="binary", domain=[a, r])
    overrun = gp.Variable(m, "overrun", type="positive", domain=d)
    one_plan = gp.Equation(m, "one_plan", domain=a)
    one_plan[a] = gp.Sum(known[r], weight[a, r]) == 1
    plan_budget = gp.Equation(m, "plan_budget", domain=d)
    plan_budget[d] = (
        gp.Sum([a, known[r]], plan_net[a, r, d] * weight[a, r])
        <= m["budget"][d] + overrun[d]
    )
    cost = gp.Sum([a, known[r]], plan_cost[a, r] * weight[a, r])
    parts = {
        "equations": [one_plan, plan_budget],
        "sense": gp.Sense.MIN,
        "objective": cost + OVERRUN_COST * gp.Sum(d, overrun[d]),
    }
    mixture = gp.Model(m, "mixture", problem=gp.Problem.RMIP, **parts)
    selection = gp.Model(m, "selection", problem=gp.Problem.MIP, **parts)
    return mixture, selection


def _solve(model: gp.Model, gap: float) -> None:
    options = gp.Options(relative_optimality_gap=gap, threads=4)
    model.solve(solver="CPLEX", options=options)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        raise RuntimeError(f"No solution of {model.name}: {model.status.name}")


def solve_by_machine(
    all_machines: gp.Model, new_plan: gp.Model, gap: float = 5e-4
) -> float:
    """Solve with column generation, and return a lower bound for the difference."""
    m = all_machines.container
    mixture, selection = build_masters(m)
    a, s, d, r = m["a"], m["s"], m["d"], m["r"]
    now, known, price = m["now"], m["known"], m["price"]
    choose, short = m["choose"], m["short"]
    surplus, shortage = m["surplus"], m["shortage"]
    plan_step = gp.Parameter(m, "plan_step", domain=[a, r, s])
    plan_short = gp.Parameter(m, "plan_short", domain=[a, r, d])
    used = gp.Parameter(m, "used", domain=[a, r], description="share of a plan")
    budget_cost = gp.Parameter(m, "budget_cost")
    machines = a.toList()
    bound = 0.0
    for number in range(1, MOST_ROUNDS + 1):
        # One new plan for each machine at the prices of this round
        budget_cost[...] = gp.Sum(d, price[d] * m["budget"][d])
        round_bound = -budget_cost.toValue()
        for machine in machines:
            now.setRecords([machine])
            _solve(new_plan, gap=2e-4)
            round_bound += new_plan.objective_estimation
        bound = max(bound, round_bound)

        new = str(number)
        m["plan_cost"][a, new] = gp.Sum(d, surplus.l[a, d] + shortage.l[a, d])
        m["plan_net"][a, new, d] = surplus.l[a, d] - shortage.l[a, d]
        plan_step[a, new, s] = choose.l[a, s]
        plan_short[a, new, d] = short.l[a, d]
        known[new] = True

        # The best mixture of all plans gives the next prices
        _solve(mixture, gap=0)
        price[d] = -m["plan_budget"].m[d]
        if mixture.objective_value - bound <= gap * bound:
            break

    # Solve the model of all machines with the steps and days of the used plans
    used[a, r] = m["weight"].l[a, r]
    _solve(selection, gap=1e-5)
    used[a, r] = used[a, r] + m["weight"].l[a, r]
    choose.up[a, s] = gp.Sum(r, plan_step[a, r, s] * used[a, r]) > 0.001
    short.up[a, d] = gp.Sum(r, plan_short[a, r, d] * used[a, r]) > 0.001
    now.setRecords(machines)
    _solve(all_machines, gap=1e-5)
    return bound


def main() -> None:
    name = sys.argv[1] if len(sys.argv) > 1 else "5_25_1"
    method = sys.argv[2] if len(sys.argv) > 2 else "one_model"
    all_machines, new_plan = build_models(load(name))
    if method == "by_machine":
        bound = solve_by_machine(all_machines, new_plan)
    else:
        _solve(all_machines, gap=1e-6)
        bound = all_machines.objective_estimation

    print(f"Difference: {all_machines.objective_value:,.2f}, at least {bound:,.2f}")
    m = all_machines.container
    steps, y, u = m["choose"].toDict(), m["y"].toDict(), m["u"].toDict()
    for (machine, step), chosen in steps.items():
        if chosen > 0.5:
            x = int(step) / STEPS
            print(f"{machine}: x = {x}, y = {y[machine]:.4f}, u = {u[machine]:.4f}")


if __name__ == "__main__":
    main()
