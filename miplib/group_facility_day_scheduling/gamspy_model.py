"""Choose a facility and a day for each item, with few groups and little delay."""

import sys

import gamspy as gp
import pandas as pd

from miplib.group_facility_day_scheduling.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.items.index, description="items")
    k = gp.Set(
        m,
        "k",
        records=[f"kind-{kind}" for kind in sorted(data.items["kind"].unique())],
        description="kinds",
    )
    f = gp.Set(
        m,
        "f",
        records=[f"facility-{number}" for number in range(1, data.facilities + 1)],
        description="facilities",
    )
    d = gp.Set(m, "d", records=range(1, data.days + 1), description="days")
    kind = gp.Set(
        m,
        "kind",
        domain=[i, k],
        records=[
            (item, f"kind-{number}") for item, number in data.items["kind"].items()
        ],
        description="kind of the item",
    )
    allowed = gp.Set(
        m,
        "allowed",
        domain=[i, f],
        records=[(item, f"facility-{number}") for item, number in data.allowed],
        description="the facility can process the item",
    )

    # Parameters
    produced = gp.Parameter(m, "produced", domain=i, records=data.items["produced"])
    deadline = gp.Parameter(m, "deadline", domain=i, records=data.items["deadline"])

    can = gp.Set(m, "can", domain=[i, f, d], description="possible facilities and days")
    can[allowed[i, f], d] = d.val > produced[i]
    possible = gp.Set(m, "possible", domain=[k, f, d], description="possible groups")
    possible[k, f, d] = gp.Sum(gp.Domain(kind[i, k], can[i, f, d]), 1)

    # Variables
    process = gp.Variable(
        m,
        "process",
        type="binary",
        domain=[i, f, d],
        description="1 if the item is processed there on this day",
    )
    group = gp.Variable(
        m,
        "group",
        type="binary",
        domain=[k, f, d],
        description="1 if the facility has a group of this kind on this day",
    )

    # Equations
    once = gp.Equation(m, "once", domain=i, description="each item is processed once")
    once[i] = gp.Sum(can[i, f, d], process[i, f, d]) == 1
    in_group = gp.Equation(
        m, "in_group", domain=[i, f, d], description="an item needs a group of its kind"
    )
    in_group[can[i, f, d]] = process[i, f, d] <= gp.Sum(kind[i, k], group[k, f, d])
    one_group = gp.Equation(
        m, "one_group", domain=[f, d], description="one group for a facility and day"
    )
    one_group[f, d] = gp.Sum(possible[k, f, d], group[k, f, d]) <= 1
    day_limit = gp.Equation(m, "day_limit", domain=d, description="items per day")
    day_limit[d] = gp.Sum(can[i, f, d], process[i, f, d]) <= data.max_items

    return gp.Model(
        m,
        "group_facility_day_scheduling",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        # One day of delay costs as much as 100 groups.
        objective=gp.Sum(possible[k, f, d], group[k, f, d])
        + 100
        * gp.Sum(
            can[i, f, d].where[d.val > deadline[i]],
            (d.val - deadline[i]) * process[i, f, d],
        ),
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The best value is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def get_schedule(model: gp.Model) -> pd.DataFrame:
    """Return the facility and the day of each item."""
    records = model.container["process"].records
    chosen = records[records["level"] > 0.5]
    return pd.DataFrame(
        {
            "facility": chosen["f"].str.removeprefix("facility-").astype(int).tolist(),
            "day": chosen["d"].astype(int).tolist(),
        },
        index=chosen["i"].tolist(),
    )


def main(name: str = "n25f5d20m10k3") -> None:
    data = load(name)
    model = build_model(data)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    schedule = get_schedule(model).join(data.items)
    print(f"Objective value: {model.objective_value:.0f}")
    print(f"Lower bound: {model.objective_estimation:.1f}")
    delay = (schedule["day"] - schedule["deadline"]).clip(lower=0).sum()
    print(f"Days of delay: {delay}")
    for (day, facility), items in schedule.groupby(["day", "facility"]):
        kind = items["kind"].iloc[0]
        print(f"Day {day}, facility {facility}, kind {kind}: {' '.join(items.index)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
