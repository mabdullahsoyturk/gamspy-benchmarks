"""Choose new times for the trains after a delay, so that people arrive early."""

import sys

import gamspy as gp
import numpy as np
import pandas as pd

from miplib.train_rescheduling.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    trains, stations = data.planned.shape
    # The delayed train either waits at a station, or it is on the way to it.
    late = data.planned[data.delayed - 1] > data.delay_start
    late_station = int(np.argmax(late)) + 1

    # Sets
    i = gp.Set(m, "i", records=range(1, trains + 1), description="trains")
    j = gp.Set(m, "j", records=range(1, stations + 1), description="stations")
    middle = gp.Set(
        m,
        "middle",
        domain=j,
        records=range(2, stations),
        description="stations between the first and the last one",
    )
    before_last = gp.Set(
        m,
        "before_last",
        domain=j,
        records=range(1, stations),
        description="all but one",
    )
    late_stop = gp.Set(
        m,
        "late_stop",
        domain=[i, j],
        records=[(data.delayed, late_station)],
        description="next station of the delayed train",
    )
    b = gp.Set(
        m,
        "b",
        records=range(data.latest.bit_length()),
        description="binary digits of a time",
    )

    # Parameters
    planned = gp.Parameter(m, "planned", domain=[i, j], records=data.planned)
    travel = gp.Parameter(
        m,
        "travel",
        domain=j,
        records=np.array([*data.travel, 0]),
        description="minutes to the next station",
    )
    first = gp.Parameter(m, "first", domain=j, records=np.array(data.first_passenger))
    passengers = gp.Parameter(
        m,
        "passengers",
        domain=j,
        records=np.array(data.passengers),
        description="people who arrive in a minute",
    )
    # After the planned departure of the last train, no more people arrive.
    final = gp.Parameter(m, "final", domain=j, records=data.planned[-1])
    soonest = gp.Parameter(
        m,
        "soonest",
        domain=i,
        records=data.planned[:, -2] + data.travel[-1],
        description="earliest arrival at the last station",
    )

    # Variables
    arrive = gp.Variable(m, "arrive", type="integer", domain=[i, j])
    depart = gp.Variable(m, "depart", type="integer", domain=[i, j])
    arrive.up[i, j] = data.latest
    depart.up[i, j] = data.latest
    arrive.fx[i, "1"] = 0
    depart.lo[i, before_last] = planned[i, before_last]
    # Before the delay, all trains are on time.
    depart.fx[i, before_last].where[planned[i, before_last] <= data.delay_start] = (
        planned[i, before_last]
    )
    cutoff = gp.Variable(
        m,
        "cutoff",
        type="integer",
        domain=[i, j],
        description="the train takes the people who came until this time",
    )
    cutoff.lo[i, middle] = first[middle]
    cutoff.up[i, middle] = final[middle]
    cutoff.fx[str(trains), middle] = final[middle]
    board = gp.Variable(
        m, "board", type="positive", domain=[i, j], description="people who get on"
    )
    on_train = gp.Variable(
        m,
        "on_train",
        type="positive",
        domain=[i, j],
        description="people in the train after the station",
    )
    on_train.up[i, j] = data.capacity
    leaves_with_all = gp.Variable(
        m,
        "leaves_with_all",
        type="binary",
        domain=[i, j],
        description="1 only if everybody gets on until the train departs",
    )
    was_last = gp.Variable(
        m,
        "was_last",
        type="binary",
        domain=[i, j],
        description="1 only if everybody gets on, and nobody comes later",
    )
    is_full = gp.Variable(
        m, "is_full", type="binary", domain=[i, j], description="1 only if it is full"
    )
    much_space = gp.Variable(
        m,
        "much_space",
        type="binary",
        domain=[i, j],
        description="1 only if at least 100 people can get on",
    )
    digit = gp.Variable(
        m,
        "digit",
        type="binary",
        domain=[i, b],
        description="binary digits of the minutes after the earliest arrival",
    )
    counted = gp.Variable(
        m,
        "counted",
        type="positive",
        domain=[i, b],
        description="people in the train if the digit is 1, otherwise 0",
    )

    # Equations
    drive = gp.Equation(m, "drive", domain=[i, j], description="time between stations")
    drive[i, j].where[before_last[j]] = arrive[i, j.lead(1)] >= depart[i, j] + travel[j]
    wait = gp.Equation(
        m, "wait", domain=[i, j], description="first arrive, then depart"
    )
    wait[i, j] = depart[i, j] >= arrive[i, j]
    end = gp.Equation(m, "end", domain=i, description="the last station")
    end[i] = depart[i, str(stations)] == arrive[i, str(stations)]
    delay = gp.Equation(m, "delay", domain=[i, j], description="the delay is over")
    delay[late_stop[i, j]] = depart[i, j] >= data.delay_start + data.delay
    delay_travel = gp.Equation(
        m, "delay_travel", domain=[i, j], description="the delay is on the way"
    )
    delay_travel[late_stop[i, j]].where[
        (gp.Ord(j) > 1) & (data.delay_start < planned[i, j.lag(1)] + travel[j.lag(1)])
    ] = arrive[i, j] >= depart[i, j.lag(1)] + travel[j.lag(1)] + data.delay
    order = gp.Equation(m, "order", domain=i, description="order at the first station")
    order[i].where[gp.Ord(i) > 1] = depart[i, "1"] >= depart[i.lag(1), "1"] + 1
    one_train = gp.Equation(
        m, "one_train", domain=[i, j], description="one train at a station"
    )
    one_train[i, middle[j]].where[gp.Ord(i) > 1] = (
        arrive[i, j] >= depart[i.lag(1), j] + 2
    )
    present = gp.Equation(
        m, "present", domain=[i, j], description="people get on before the departure"
    )
    present[i, middle] = cutoff[i, middle] <= depart[i, middle]
    since = cutoff[i.lag(1), middle] + first[middle].where[gp.Ord(i) == 1]
    in_order = gp.Equation(m, "in_order", domain=[i, j], description="first come first")
    in_order[i, middle] = cutoff[i, middle] >= since
    get_on = gp.Equation(m, "get_on", domain=[i, j], description="people who get on")
    get_on[i, middle] = board[i, middle] == passengers[middle] * (
        cutoff[i, middle] - since
    )
    count = gp.Equation(m, "count", domain=[i, j], description="people in the train")
    count[i, j] = on_train[i, j] == on_train[i, j.lag(1)] + board[i, j].where[middle[j]]
    reason = gp.Equation(
        m, "reason", domain=[i, j], description="why nobody else gets on"
    )
    reason[i, middle] = cutoff[i, middle] - since <= (final[middle] - first[middle]) * (
        leaves_with_all[i, middle] + was_last[i, middle] + is_full[i, middle]
    )
    until_departure = gp.Equation(
        m, "until_departure", domain=[i, j], description="reason 1"
    )
    until_departure[i, middle] = cutoff[i, middle] >= depart[
        i, middle
    ] - data.latest * (1 - leaves_with_all[i, middle])
    until_final = gp.Equation(m, "until_final", domain=[i, j], description="reason 2")
    until_final[i, middle] = (
        cutoff[i, middle]
        >= first[middle] + (final[middle] - first[middle]) * was_last[i, middle]
    )
    until_full = gp.Equation(m, "until_full", domain=[i, j], description="reason 3")
    until_full[i, middle] = (
        on_train[i, middle] + passengers[middle]
        >= (data.capacity + 1) * is_full[i, middle]
    )
    space = gp.Equation(m, "space", domain=[i, j], description="space in the train")
    space[i, middle[j]] = (
        data.capacity - on_train[i, j.lag(1)] >= 100 * much_space[i, j]
    )
    slow = gp.Equation(
        m, "slow", domain=[i, j], description="20 people in a minute, or 50"
    )
    slow[i, middle] = (
        board[i, middle]
        <= 20 * (depart[i, middle] - arrive[i, middle])
        + data.capacity * much_space[i, middle]
    )
    fast = gp.Equation(m, "fast", domain=[i, j], description="50 people in a minute")
    fast[i, middle] = board[i, middle] <= 50 * (depart[i, middle] - arrive[i, middle])
    digits = gp.Equation(m, "digits", domain=i, description="arrival from the digits")
    digits[i] = arrive[i, str(stations)] == soonest[i] + gp.Sum(
        b, 2**b.val * digit[i, b]
    )
    count_digit = gp.Equation(
        m, "count_digit", domain=[i, b], description="count people for each digit"
    )
    count_digit[i, b] = counted[i, b] >= on_train[i, str(stations)] - data.capacity * (
        1 - digit[i, b]
    )

    return gp.Model(
        m,
        "train_rescheduling",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(i, soonest[i] * on_train[i, str(stations)])
        + gp.Sum([i, b], 2**b.val * counted[i, b]),
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The best value is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    # A digit that is only almost 1 would change the objective, so allow no deviation.
    model.solve(solver="CPLEX", options=options, solver_options={"epint": 0})


def get_timetable(model: gp.Model, name: str) -> pd.DataFrame:
    """Return `arrive`, `depart` or `on_train` for each train and station."""
    values = model.container[name].toDense().round().astype(int)
    trains, stations = values.shape
    return pd.DataFrame(values, range(1, trains + 1), range(1, stations + 1))


def main(name: str = "instance.6") -> None:
    model = build_model(load(name))
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    people = get_timetable(model, "on_train").iloc[:, -1]
    print(f"Sum of the arrival times of all people: {model.objective_value:,.0f}")
    print(f"Lower bound: {model.objective_estimation:,.0f}")
    print(f"Average arrival: minute {model.objective_value / people.sum():.1f}")
    for symbol in ("arrive", "depart", "on_train"):
        print(f"\n{symbol}\n{get_timetable(model, symbol).to_string()}")


if __name__ == "__main__":
    main(*sys.argv[1:])
