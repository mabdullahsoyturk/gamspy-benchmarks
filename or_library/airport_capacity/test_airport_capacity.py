from functools import cache

import gamspy as gp
import numpy as np
import pytest

from common.reference import Proven, Published
from or_library.airport_capacity.data_loader import get_name, load, parse
from or_library.airport_capacity.gamspy_model import build_model

# A period has its arrivals, its departures and an envelope. The envelope is a radius,
# or a pair of limits for arrivals and departures.
Envelope = float | tuple[int, int]
Periods = list[tuple[int, int, Envelope]]


def write_text(periods: Periods) -> str:
    """Return the periods in the format of the files."""
    lines = []
    for t, (arrivals, departures, envelope) in enumerate(periods, 1):
        line = f"periodo {t},   arrivi {arrivals},   partenze {departures},   "
        if isinstance(envelope, tuple):
            line += f"y-arr {envelope[0]},   x-part {envelope[1]}"
        else:
            line += f"raggio envelope {envelope:.6f}"
        lines.append(line)
    return "\n".join(lines)


def fits(arrivals: int, departures: int, envelope: Envelope) -> bool:
    if isinstance(envelope, tuple):
        return arrivals <= envelope[0] and departures <= envelope[1]
    return arrivals**2 + departures**2 <= envelope**2


def find_lowest(periods: Periods) -> float:
    """Return the lowest cost, by trying every plan."""

    def serve(queue: tuple[int, ...], flights: int) -> tuple[tuple[int, ...], float]:
        """Handle the first flights of the queue, and let the others wait."""
        waiting = [n + 1 for n in queue[flights:]]
        return tuple(waiting), sum(n**1.1 - (n - 1) ** 1.1 for n in waiting)

    @cache
    def search(t: int, arrivals: tuple[int, ...], departures: tuple[int, ...]) -> float:
        # A queue has the periods that each flight has waited, with the longest first.
        if t == len(periods):
            return 0
        arrivals += (0,) * periods[t][0]
        departures += (0,) * periods[t][1]
        best = float("inf")
        for i in range(len(arrivals) + 1):
            for j in range(len(departures) + 1):
                if fits(i, j, periods[t][2]):
                    left, cost = serve(arrivals, i)
                    others, more = serve(departures, j)
                    best = min(best, cost + more + search(t + 1, left, others))
        return best

    return search(0, (), ())


def make_random(seed: int) -> Periods:
    """Return 5 periods with too little capacity for all flights."""
    random = np.random.default_rng(seed)
    periods = []
    for _ in range(5):
        arrivals, departures = map(int, random.integers(0, 5, 2))
        if random.random() < 0.5:
            envelope = tuple(map(int, random.integers(0, 4, 2)))
        else:
            envelope = float(random.uniform(0.5, 4))
        periods.append((arrivals, departures, envelope))
    return periods


def get_cost(periods: Periods, model: gp.Model) -> float:
    """Check the plan and return its cost, without the equations of the model."""
    handled = {kind: np.zeros((len(periods),) * 2) for kind in ("arrival", "departure")}
    for (kind, p, t), value in model.container["handle"].toDict().items():
        handled[kind][int(p) - 1, int(t) - 1] = value
    cost = 0
    for i, plan in enumerate(handled.values()):
        assert np.abs(plan - plan.round()).max() < 1e-6
        assert (np.tril(plan, -1) == 0).all()  # no flight is early
        flights = np.array([period[i] for period in periods])
        waiting = flights - plan.sum(axis=1)
        assert (waiting > -1e-6).all()
        for p in range(len(periods)):
            waited = np.arange(len(periods) + 1 - p)
            cost += np.append(plan[p, p:], waiting[p]) @ waited**1.1
    totals = [plan.sum(axis=0).round() for plan in handled.values()]
    for arrivals, departures, period in zip(*totals, periods, strict=True):
        assert fits(arrivals, departures, period[2])
    return cost


def solve(model: gp.Model) -> float:
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def read_periods(name: str) -> Periods:
    """Return the periods of a problem, with an envelope as in the file."""
    data = load(name)
    flights = data.flights.pivot(index="period", columns="kind", values="flights")
    limits = data.limits.pivot(
        index=["period", "choice"], columns="kind", values="limit"
    )
    periods = []
    for period, row in flights.iterrows():
        pairs = limits.loc[period].to_numpy()
        # Several pairs come from a circle. This is the smallest one around all of them.
        circle = float((pairs**2).sum(axis=1).max() ** 0.5 + 1e-9)
        envelope = tuple(map(int, pairs[0])) if len(pairs) == 1 else circle
        periods.append((row["arrival"], row["departure"], envelope))
    return periods


def test_parser():
    data = parse(
        "periodo 1,   arrivi 4,   partenze 3,   raggio envelope 3.516717\n"
        "periodo 2,   arrivi 6,   partenze 0,   y-arr 10,   x-part 13\n"
    )
    assert data.flights.to_numpy().tolist() == [
        *(["arrival", 1, 4], ["departure", 1, 3]),
        *(["arrival", 2, 6], ["departure", 2, 0]),
    ]
    # The pairs (0, 3), (1, 3), (2, 2) and (3, 1) are inside the circle, and (0, 3) is
    # never better than (1, 3).
    assert data.limits.to_numpy().tolist() == [
        *(["arrival", 1, 1, 1], ["departure", 1, 1, 3]),
        *(["arrival", 1, 2, 2], ["departure", 1, 2, 2]),
        *(["arrival", 1, 3, 3], ["departure", 1, 3, 1]),
        *(["arrival", 2, 1, 10], ["departure", 2, 1, 13]),
    ]


def test_parser_with_second_layout():
    data = parse(
        "time\t\t\t\tenvelope\t\nperiod\tarrivals departures\tray/coeff\n"
        "   1\t   4\t    5\t\tray 1.2\n   2\t   6\t    8\t\t y 20 - x 16\n"
    )
    assert data.flights["flights"].tolist() == [4, 5, 6, 8]
    assert data.limits["limit"].tolist() == [0, 1, 1, 0, 20, 16]


def test_wrong_files():
    with pytest.raises(ValueError, match="one line for each period"):
        parse("periodo 2,   arrivi 4,   partenze 3,   raggio envelope 3.5")
    with pytest.raises(ValueError, match="Unknown problem"):
        load("chicago-tab3/Chicago459/Both/4")


def test_names():
    path = "new/Copia di Fifo-Chicago565/Both/Test4/statistiche.txt"
    assert get_name(path) == "Chicago565/Both/4"
    assert get_name("Both/Prova1/statistiche.txt") == "Both/1"
    assert get_name("Both/Prova1/soluzione.txt") == ""


# Together, these problems catch a model without any one of its rules, except for the
# one that choices are whole. A larger problem below does that.
@pytest.mark.parametrize("seed", range(5))
def test_random_problems(seed):
    periods = make_random(seed)
    model = build_model(parse(write_text(periods)))
    lowest = find_lowest(periods)
    assert solve(model) == pytest.approx(lowest)
    assert get_cost(periods, model) == pytest.approx(lowest)


PUBLISHED = "Dell'Olmo and Lulli, file soluzione.txt"
DOWNLOAD = pytest.mark.download
LARGE = [pytest.mark.download, pytest.mark.full_license]


@pytest.mark.parametrize(
    ("name", "reference"),
    [
        ("chicago-tab3/Chicago459/Both/1", Published(1093.218108, PUBLISHED)),
        ("chicago-tab3/Chicago459/Circonf/1", Published(3678.613726, PUBLISHED)),
        # Fractional choices would be better than whole ones here.
        ("chicago-tab3/Chicago565/Both/2", Published(4550.117088, PUBLISHED)),
        ("chicago-tab3/Chicago459/Rettangoli/1", Published(1514.395139, PUBLISHED)),
        pytest.param(
            "chicago-tab6/Chicago565/Both/4",
            Published(1010.401020, PUBLISHED),
            marks=DOWNLOAD,
        ),
        pytest.param(
            "milan-tab2/Fiumicino/Both/1",
            Published(116.692748, PUBLISHED),
            marks=DOWNLOAD,
        ),
        # The plan in the file costs 79.063643. It leaves out one way to share the
        # capacity. See the README.
        pytest.param(
            "milan-tab2/Fiumicino/Both/3",
            Proven(76.653998, "our own solve"),
            marks=DOWNLOAD,
        ),
        pytest.param(
            "milan273-tab5/Both/2", Published(720.162931, PUBLISHED), marks=LARGE
        ),
    ],
)
def test_references(name, reference):
    model = build_model(load(name))
    assert reference.matches(solve(model))
    assert reference.matches(get_cost(read_periods(name), model))
