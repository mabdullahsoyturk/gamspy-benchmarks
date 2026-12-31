"""Airport capacity: share the runways between arrivals and departures."""

import sys

import gamspy as gp

from or_library.airport_capacity.data_loader import Data, load

# A flight that waits for n periods costs n ** EXPONENT.
EXPONENT = 1.1


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    periods, limits = data.flights["period"].unique(), data.limits

    # Sets
    k = gp.Set(m, "k", records=data.flights["kind"].unique(), description="kinds")
    t = gp.Set(m, "t", records=periods, description="periods")
    p = gp.Alias(m, "p", t)
    c = gp.Set(m, "c", records=limits["choice"].unique(), description="choices")
    choices = gp.Set(
        m,
        "choices",
        domain=[t, c],
        records=limits[["period", "choice"]].drop_duplicates(),
        description="ways to share the capacity of a period",
    )

    # Parameters
    flights = gp.Parameter(
        m,
        "flights",
        domain=[k, t],
        records=data.flights,
        description="flights that are planned for a period",
    )
    limit = gp.Parameter(
        m,
        "limit",
        domain=[k, t, c],
        records=limits,
        description="most flights of a kind with this choice",
    )
    delay_cost = gp.Parameter(
        m, "delay_cost", domain=[p, t], description="cost of a flight of p in period t"
    )
    delay_cost[p, t].where[t.val > p.val] = (t.val - p.val) ** EXPONENT
    end_cost = gp.Parameter(
        m, "end_cost", domain=p, description="cost of a flight that waits until the end"
    )
    end_cost[p] = (len(periods) + 1 - p.val) ** EXPONENT

    # Variables
    choose = gp.Variable(
        m,
        "choose",
        type="binary",
        domain=[t, c],
        description="1 if the capacity is shared in this way",
    )
    handle = gp.Variable(
        m,
        "handle",
        type="positive",
        domain=[k, p, t],
        description="flights planned for period p that land or take off in period t",
    )
    wait = gp.Variable(
        m,
        "wait",
        type="positive",
        domain=[k, p],
        description="flights planned for period p that still wait at the end",
    )

    # Equations
    choose_one = gp.Equation(m, "choose_one", domain=t, description="share capacity")
    choose_one[t] = gp.Sum(choices[t, c], choose[t, c]) == 1
    plan = gp.Equation(m, "plan", domain=[k, p], description="count each flight once")
    plan[k, p] = (
        gp.Sum(t.where[t.val >= p.val], handle[k, p, t]) + wait[k, p] == flights[k, p]
    )
    capacity = gp.Equation(
        m, "capacity", domain=[k, t], description="keep the limit of the choice"
    )
    capacity[k, t] = gp.Sum(p.where[p.val <= t.val], handle[k, p, t]) <= gp.Sum(
        choices[t, c], limit[k, t, c] * choose[t, c]
    )

    return gp.Model(
        m,
        "airport",
        equations=m.getEquations(),
        problem="MIP",
        sense="min",
        objective=gp.Sum([k, p, t], delay_cost[p, t] * handle[k, p, t])
        + gp.Sum([k, p], end_cost[p] * wait[k, p]),
    )


def main(name: str = "chicago-tab3/Chicago459/Both/1") -> None:
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total cost {model.objective_value:.6f}")
    handled = model.container["handle"].toDict()
    print("  period  arrivals  departures")
    for period in data.flights["period"].unique():
        arrivals, departures = (
            sum(v for (k, _, t), v in handled.items() if (k, t) == (kind, str(period)))
            for kind in ("arrival", "departure")
        )
        print(f"  {period:6}  {arrivals:8.0f}  {departures:10.0f}")


if __name__ == "__main__":
    main(*sys.argv[1:])
