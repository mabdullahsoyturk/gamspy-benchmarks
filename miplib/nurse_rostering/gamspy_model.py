"""Assign shifts to nurses for four weeks, with as few broken wishes as possible."""

import sys
from collections import Counter

import gamspy as gp

from miplib.nurse_rostering.data_loader import Contract, Data, load


def get_costs(data: Data, contract: Contract) -> list[tuple[str, int, int, int]]:
    """Return the points for all stretches of days in a row with work, or without.

    A stretch has a kind, a first day and a last day. A stretch of work also costs a
    point for each weekend of which it has only one day.
    """
    costs = []
    for first in range(data.days):
        for last in range(first, data.days):
            length = last - first + 1
            for kind, (fewest, most) in {
                "work": contract.work,
                "free": contract.free,
            }.items():
                points = max(0, fewest - length) + max(0, length - most)
                if kind == "work":
                    points += data.get_weekday(first) == "Sunday" and first > 0
                    points += (
                        data.get_weekday(last) == "Saturday" and last < data.days - 1
                    )
                costs.append((kind, first + 1, last + 1, points))
    return costs


def find_patterns(data: Data) -> list[tuple[int, list[tuple[int, str]]]]:
    """Return all places in the calendar where an unwanted pattern can be.

    Each place has the number of the pattern, and its days and shifts.
    """
    places = []
    for number, pattern in enumerate(data.patterns):
        for first in range(data.days - len(pattern) + 1):
            days = range(first, first + len(pattern))
            if all(
                weekday in ("Any", data.get_weekday(day))
                for day, (weekday, _) in zip(days, pattern, strict=True)
            ):
                shifts = [shift for _, shift in pattern]
                places.append((number, list(zip(days, shifts, strict=True))))
    return places


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    contracts = data.contracts
    places = {f"h{i}": place for i, place in enumerate(find_patterns(data), start=1)}
    weekends = [
        (day + 1, day + 2)
        for day in range(data.days - 1)
        if data.get_weekday(day) == "Saturday"
    ]

    # Sets
    n = gp.Set(m, "n", records=list(contracts), description="nurses")
    s = gp.Set(m, "s", records=data.shifts, description="shifts")
    d = gp.Set(m, "d", records=range(1, data.days + 1), description="days")
    b, e = gp.Alias(m, "b", d), gp.Alias(m, "e", d)
    k = gp.Set(m, "k", records=["work", "free"], description="kinds of stretches")
    other = gp.Alias(m, "other", k)
    w = gp.Set(m, "w", records=range(1, len(weekends) + 1), description="weekends")
    v = gp.Alias(m, "v", w)
    weekend = gp.Set(
        m,
        "weekend",
        domain=[w, b, e],
        records=[(i, *days) for i, days in enumerate(weekends, start=1)],
        description="Saturday and Sunday of the weekend",
    )
    h = gp.Set(m, "h", records=list(places), description="places of unwanted patterns")
    unwanted = gp.Set(
        m,
        "unwanted",
        domain=[n, h],
        records=[
            (nurse, place)
            for nurse, contract in contracts.items()
            for place, (number, _) in places.items()
            if number in contract.patterns
        ],
        description="the nurse doesn't want the pattern",
    )
    with_shift = gp.Set(
        m,
        "with_shift",
        domain=[h, d, s],
        records=[
            (place, day + 1, shift)
            for place, (_, entries) in places.items()
            for day, wanted in entries
            for shift in data.shifts
            if wanted in ("Any", shift)
        ],
        description="the pattern has the shift on this day",
    )
    without_shift = gp.Set(
        m,
        "without_shift",
        domain=[h, d],
        records=[
            (place, day + 1)
            for place, (_, entries) in places.items()
            for day, wanted in entries
            if wanted == "None"
        ],
        description="the pattern has a free day",
    )

    # Parameters
    cover = gp.Parameter(
        m,
        "cover",
        domain=[d, s],
        records=[
            (day + 1, shift, data.cover.get((data.get_weekday(day), shift), 0))
            for day in range(data.days)
            for shift in data.shifts
        ],
        description="nurses that the shift needs",
    )
    points = gp.Parameter(
        m,
        "points",
        domain=[n, k, b, e],
        records=[
            (nurse, *cost)
            for nurse, contract in contracts.items()
            for cost in get_costs(data, contract)
        ],
        description="points for the stretch from day b to day e",
    )
    requests = Counter(
        [
            (nurse, day + 1, shift)
            for nurse, day in data.days_off
            for shift in data.shifts
        ]
        + [(nurse, day + 1, shift) for nurse, shift, day in data.shifts_off]
    )
    off = gp.Parameter(
        m,
        "off",
        domain=[n, d, s],
        records=[(*key, number) for key, number in requests.items()],
        description="requests of the nurse against this shift",
    )
    fewest = gp.Parameter(
        m,
        "fewest",
        domain=n,
        records=[(nurse, contract.shifts[0]) for nurse, contract in contracts.items()],
        description="fewest shifts",
    )
    most = gp.Parameter(
        m,
        "most",
        domain=n,
        records=[(nurse, contract.shifts[1]) for nurse, contract in contracts.items()],
        description="most shifts",
    )
    limit = gp.Parameter(
        m,
        "limit",
        domain=n,
        records=[
            (nurse, contract.weekends)
            for nurse, contract in contracts.items()
            if contract.weekends
        ],
        description="most weekends with work in a row, or 0 without a limit",
    )

    # Variables
    x = gp.Variable(
        m,
        "x",
        type="binary",
        domain=[n, d, s],
        description="1 if the nurse has the shift on this day",
    )
    stretch = gp.Variable(
        m,
        "stretch",
        type="binary",
        domain=[n, k, b, e],
        description="1 for a stretch of this kind from day b to day e",
    )
    too_few = gp.Variable(
        m, "too_few", type="positive", domain=n, description="missing shifts"
    )
    too_many = gp.Variable(
        m, "too_many", type="positive", domain=n, description="shifts above the limit"
    )
    differ = gp.Variable(
        m,
        "differ",
        type="positive",
        domain=[n, w, s],
        description="1 for a shift on only one day of the weekend",
    )
    busy = gp.Variable(
        m,
        "busy",
        type="positive",
        domain=[n, w],
        description="1 if the nurse works on the weekend",
    )
    long_row = gp.Variable(
        m,
        "long_row",
        type="positive",
        domain=[n, w],
        description="1 if this weekend starts a row above the limit",
    )
    hit = gp.Variable(
        m,
        "hit",
        type="positive",
        domain=[n, h],
        description="1 if the nurse has the unwanted pattern",
    )

    # Equations
    enough = gp.Equation(m, "enough", domain=[d, s], description="nurses for the shift")
    enough[d, s] = gp.Sum(n, x[n, d, s]) == cover[d, s]
    begin = gp.Equation(m, "begin", domain=n, description="a stretch starts on day 1")
    begin[n] = gp.Sum([k, e], stretch[n, k, "1", e]) == 1
    turns = gp.Equation(
        m, "turns", domain=[n, k, d], description="the other kind comes next"
    )
    turns[n, k, d].where[d.ord > 1] = gp.Sum(
        e.where[e.ord >= d.ord], stretch[n, k, d, e]
    ) == gp.Sum(
        gp.Domain(other, b).where[(other.ord != k.ord) & (b.ord < d.ord)],
        stretch[n, other, b, d.lag(1)],
    )
    work = gp.Equation(
        m, "work", domain=[n, d], description="one shift on each day of work"
    )
    work[n, d] = gp.Sum(s, x[n, d, s]) == gp.Sum(
        gp.Domain(b, e).where[(b.ord <= d.ord) & (e.ord >= d.ord)],
        stretch[n, "work", b, e],
    )
    at_least = gp.Equation(m, "at_least", domain=n, description="fewest shifts")
    at_least[n] = gp.Sum([d, s], x[n, d, s]) >= fewest[n] - too_few[n]
    at_most = gp.Equation(m, "at_most", domain=n, description="most shifts")
    at_most[n] = gp.Sum([d, s], x[n, d, s]) <= most[n] + too_many[n]
    saturday = gp.Equation(
        m, "saturday", domain=[n, w, s], description="shift only on Saturday"
    )
    saturday[n, w, s] = differ[n, w, s] >= gp.Sum(
        weekend[w, b, e], x[n, b, s] - x[n, e, s]
    )
    sunday = gp.Equation(
        m, "sunday", domain=[n, w, s], description="shift only on Sunday"
    )
    sunday[n, w, s] = differ[n, w, s] >= gp.Sum(
        weekend[w, b, e], x[n, e, s] - x[n, b, s]
    )
    on_saturday = gp.Equation(
        m, "on_saturday", domain=[n, w], description="work on Saturday"
    )
    on_saturday[n, w].where[limit[n] > 0] = busy[n, w] >= gp.Sum(
        gp.Domain(b, e, s).where[weekend[w, b, e]], x[n, b, s]
    )
    on_sunday = gp.Equation(m, "on_sunday", domain=[n, w], description="work on Sunday")
    on_sunday[n, w].where[limit[n] > 0] = busy[n, w] >= gp.Sum(
        gp.Domain(b, e, s).where[weekend[w, b, e]], x[n, e, s]
    )
    row = gp.Equation(
        m, "row", domain=[n, w], description="not too many weekends in a row"
    )
    row[n, w].where[(limit[n] > 0) & (w.ord + limit[n] <= len(weekends))] = (
        gp.Sum(v.where[(v.ord >= w.ord) & (v.ord <= w.ord + limit[n])], busy[n, v])
        <= limit[n] + long_row[n, w]
    )
    length = gp.Parameter(
        m,
        "length",
        domain=h,
        records=[(place, len(entries)) for place, (_, entries) in places.items()],
        description="days of the pattern",
    )
    pattern = gp.Equation(
        m, "pattern", domain=[n, h], description="no unwanted pattern"
    )
    pattern[unwanted[n, h]] = (
        gp.Sum(with_shift[h, d, s], x[n, d, s])
        + gp.Sum(without_shift[h, d], 1 - gp.Sum(s, x[n, d, s]))
        <= length[h] - 1 + hit[n, h]
    )

    return gp.Model(
        m,
        "nurse_rostering",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(
            gp.Domain(n, k, b, e).where[b.ord <= e.ord],
            points[n, k, b, e] * stretch[n, k, b, e],
        )
        + gp.Sum([n, d, s], off[n, d, s] * x[n, d, s])
        + gp.Sum(n, too_few[n] + too_many[n])
        + gp.Sum([n, w, s], differ[n, w, s])
        + gp.Sum([n, w], long_row[n, w])
        + gp.Sum(unwanted[n, h], hit[n, h]),
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The best value is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def main(name: str = "sprint02") -> None:
    data = load(name)
    model = build_model(data)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Points: {model.objective_value:.0f}")
    print(f"Lower bound: {model.objective_estimation:.1f}")
    print("Shifts of each nurse, with . for a free day:")
    x = model.container["x"].toDense()
    for nurse, table in zip(data.contracts, x, strict=True):
        days = [
            "".join(
                shift for shift, on in zip(data.shifts, day, strict=True) if on > 0.5
            )
            for day in table
        ]
        print(f"  {nurse:>3}: {''.join(day or '.' for day in days)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
