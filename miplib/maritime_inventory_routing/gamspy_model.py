"""Maritime inventory routing: ships between loading and discharging ports.

Usage: python gamspy_model.py [instance] [days] [at_once|in_steps]
"""

import itertools
import random
import sys

import gamspy as gp

from miplib.maritime_inventory_routing.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    days = len(data.rate.columns)

    # Sets
    t = gp.Set(m, "t", records=data.rate.columns, description="days")
    p = gp.Set(m, "p", records=data.ports.index, description="ports")
    q = gp.Alias(m, "q", p)
    v = gp.Set(m, "v", records=data.classes.index, description="ship classes")
    now = gp.Set(m, "now", domain=t, records=data.rate.columns, description="planned")

    # Parameters of the ports
    def of_port(name: str, records) -> gp.Parameter:
        return gp.Parameter(m, name, domain=p, records=records)

    sign = of_port("sign_", data.ports["loading"].map({True: 1, False: -1}))
    berths = of_port("berths", data.ports["berths"])
    capacity = of_port("capacity", data.ports["capacity"])
    first_stock = of_port("first_stock", data.ports["stock"])
    total_rate = gp.Parameter(
        m, "total_rate", domain=[p, t], records=data.rate.cumsum(axis="columns").stack()
    )

    # Parameters of the ships. Ships only travel between the two kinds of ports.
    routes = [
        (name, start, end)
        for name in data.classes.index
        for start, end in itertools.permutations(data.ports.index, 2)
        if data.ports.loc[start, "loading"] != data.ports.loc[end, "loading"]
    ]
    travel_days = gp.Parameter(
        m,
        "travel_days",
        domain=[v, p, q],
        records=[(*r, data.travel_days[r[0]].loc[r[1], r[2]]) for r in routes],
    )
    trip_cost = gp.Parameter(
        m,
        "trip_cost",
        domain=[v, p, q],
        records=[(*r, _cost(data, *r)) for r in routes],
    )
    cargo = gp.Parameter(m, "cargo", domain=v, records=data.classes["capacity"])
    starting = gp.Parameter(m, "starting", domain=[v, p, t], records=data.ships)
    first_fees = sum(
        data.ports.loc[port, "fee"] * number
        for (_, port, _), number in data.ships.items()
    )

    # Trips that end within the horizon
    can = gp.Set(m, "can", domain=[v, p, q, t])
    can[v, p, q, t] = (travel_days[v, p, q] > 0) & (
        t.ord + travel_days[v, p, q] <= days
    )

    # Variables
    trip = gp.Variable(m, "trip", type="binary", domain=[v, p, q, t])
    last_visit = gp.Variable(m, "last_visit", type="integer", domain=[v, p, t])
    wait = gp.Variable(m, "wait", type="integer", domain=[v, p, t])
    wait.fx[v, p, t].where[t.ord == days] = 0
    visits = gp.Variable(m, "visits", type="integer", domain=[v, p, t])
    visits.up[v, p, t] = days
    lost = gp.Variable(m, "lost", type="positive", domain=[p, t])
    total_lost = gp.Variable(m, "total_lost", type="positive", domain=[p, t])
    stock = gp.Variable(m, "stock", type="positive", domain=[p, t])
    stock.up[p, t] = capacity[p]

    # Each ship that is in a port visits it on this day, or waits
    visit = gp.Sum(can[v, p, q, t], trip[v, p, q, t]) + last_visit[v, p, t]
    arrivals = gp.Sum(
        q.where[travel_days[v, q, p] > 0], trip[v, q, p, t.lag(travel_days[v, q, p])]
    )
    ship_flow = gp.Equation(m, "ship_flow", domain=[v, p, t])
    ship_flow[v, p, now[t]] = (
        visit + wait[v, p, t] == starting[v, p, t] + wait[v, p, t.lag(1)] + arrivals
    )
    berth_limit = gp.Equation(m, "berth_limit", domain=[p, t])
    berth_limit[p, now[t]] = gp.Sum(v, visit) <= berths[p]

    # Totals from the first day on
    count_visits = gp.Equation(m, "count_visits", domain=[v, p, t])
    count_visits[v, p, now[t]] = visits[v, p, t] == visits[v, p, t.lag(1)] + visit
    count_lost = gp.Equation(m, "count_lost", domain=[p, t])
    count_lost[p, now[t]] = total_lost[p, t] == total_lost[p, t.lag(1)] + lost[p, t]
    balance = gp.Equation(m, "balance", domain=[p, t])
    balance[p, now[t]] = stock[p, t] == first_stock[p] + sign[p] * (
        total_rate[p, t] - total_lost[p, t] - gp.Sum(v, cargo[v] * visits[v, p, t])
    )

    price = data.lost_cost * gp.math.power(data.lost_discount, t.ord - 1)
    cost = (
        first_fees
        + gp.Sum(can[v, p, q, now[t]], trip_cost[v, p, q] * trip[v, p, q, t])
        - gp.Sum([v, p, now[t]], data.reward * (days - t.ord) * last_visit[v, p, t])
        + gp.Sum([p, now[t]], price * lost[p, t])
    )
    return gp.Model(
        m,
        "maritime_inventory_routing",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=cost,
    )


def _cost(data: Data, name: str, start: str, end: str) -> float:
    """Return the cost of a trip: the distance, and the fee of the port at the end."""
    ship = data.classes.loc[name]
    loaded = data.ports.loc[start, "loading"]
    rate = ship["cost"] * (1 if loaded else 1 - ship["discount"])
    return data.distance.loc[start, end] * rate + data.ports.loc[end, "fee"]


def solve_at_once(model: gp.Model, seconds: float = 300) -> float:
    """Solve the whole model, and return the lower bound."""
    options = gp.Options(relative_optimality_gap=1e-6, threads=4, time_limit=seconds)
    model.solve(solver="CPLEX", options=options)
    return model.objective_estimation


def solve_in_steps(model: gp.Model, window: int = 60, step: int = 30) -> None:
    """Plan the first days, keep a part of this plan, and plan the next days."""
    m = model.container
    v, p, q, t, now = m["v"], m["p"], m["q"], m["t"], m["now"]
    trip, last_visit, wait = m["trip"], m["last_visit"], m["wait"]
    days, classes = len(t), v.toList()
    chosen_v = gp.Set(m, "chosen_v", domain=v)
    chosen_t = gp.Set(m, "chosen_t", domain=t)

    def plan(names: list[str], first: int, end: int, work: int, start: bool) -> None:
        """Change the plan of these ship classes from the first day to the end."""
        chosen_v.setRecords(names)
        chosen_t.setRecords(range(first, end))
        for variable, index in ((trip, (p, q)), (last_visit, (p,)), (wait, (p,))):
            old = gp.math.Round(variable.l[v, *index, t])
            variable.fx[v, *index, t] = old
            variable.lo[chosen_v, *index, chosen_t] = 0
            variable.up[chosen_v, *index, chosen_t] = 1 if variable is trip else 100
        wait.up[v, p, t].where[t.ord == days] = 0
        if len(now) < days:  # ships only leave the service in the last window
            last_visit.up[v, p, t] = 0
        model.solve(
            solver="CPLEX",
            options=gp.Options(relative_optimality_gap=1e-3, threads=4),
            solver_options={"dettilim": work, "mipstart": int(start)},
        )
        if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
            raise RuntimeError(f"No solution found: {model.status.name}")

    pairs = [list(pair) for pair in itertools.combinations(classes, 2)]
    choice = random.Random(1)
    for first in range(0, days, step):
        end = min(days, first + window)
        now.setRecords(range(end))
        plan(classes, first, end, work=6000, start=False)
        for pair in choice.sample(pairs, len(pairs) // 2):
            plan(pair, first, end, work=3000, start=True)
        if end == days:
            break


def main() -> None:
    name = sys.argv[1] if len(sys.argv) > 1 else "LR1_DR02_VC01_V6a"
    days = int(sys.argv[2]) if len(sys.argv) > 2 else 120
    method = sys.argv[3] if len(sys.argv) > 3 else "at_once"
    model = build_model(load(name, days))
    if method == "in_steps":
        solve_in_steps(model)
    else:
        bound = solve_at_once(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")
    if method != "in_steps":
        print(f"Lower bound: {bound:,.2f}")

    m = model.container
    print(f"Cost: {model.objective_value:,.2f}")
    print(f"Lost cargo: {m['lost'].toDense().sum():,.2f}")
    for (ship, start, end, day), trips in m["trip"].toDict().items():
        if trips > 0.5:
            print(f"day {day}: {ship} from {start} to {end}")


if __name__ == "__main__":
    main()
