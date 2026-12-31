"""Read OR-Library airport capacity problems into DataFrames."""

import math
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    flights: pd.DataFrame  # kind, period, flights: planned arrivals and departures
    # kind, period, choice, limit: the ways to share the capacity of a period. Each
    # choice has a limit for the arrivals and one for the departures.
    limits: pd.DataFrame


def load(name: str) -> Data:
    """Load a problem by name: archive and folder, as in milan-tab2/Fiumicino/Both/1."""
    archive, _, folder = name.partition("/")
    with zipfile.ZipFile(instances.locate(HERE, archive)) as files:
        found = [path for path in files.namelist() if get_name(path) == folder]
        if len(found) != 1:
            raise ValueError(f"Unknown problem {name}.")
        return parse(files.read(found[0]).decode())


def get_name(path: str) -> str:
    """Return the short name of a problem's file, or an empty text for other files.

    .../new/Copia di Fifo-Chicago565/Both/Test4/statistiche.txt is Chicago565/Both/4.
    """
    *folders, file = path.split("/")
    if file != "statistiche.txt":
        return ""
    return re.sub("Copia di Fifo-|Prova|Test", "", "/".join(folders[-3:]))


def get_choices(radius: float) -> list[tuple[int, int]]:
    """Return the largest pairs of arrivals and departures inside a circle.

    A pair is left out if another one allows more of one kind and not less of the other.
    """
    square = math.floor(radius**2)
    most = [(a, math.isqrt(square - a**2)) for a in range(math.isqrt(square) + 1)]
    after = [departures for _, departures in most[1:]] + [-1]
    return [pair for pair, other in zip(most, after, strict=True) if pair[1] > other]


def parse(text: str) -> Data:
    # Each line has a period, its arrivals and departures, and either the radius of a
    # circle or the limits for arrivals (y) and departures (x). There are two layouts.
    lines = [line for line in text.splitlines() if re.match(r"(periodo)?\s*\d", line)]
    lines = [re.findall(r"\d+\.?\d*", line) for line in lines]
    if [int(line[0]) for line in lines] != list(range(1, len(lines) + 1)):
        raise ValueError("The file doesn't have one line for each period.")
    flights, limits = [], []
    for period, arrivals, departures, *envelope in lines:
        flights.append(("arrival", int(period), int(arrivals)))
        flights.append(("departure", int(period), int(departures)))
        if len(envelope) == 1:
            choices = get_choices(float(envelope[0]))
        else:
            choices = [(int(envelope[0]), int(envelope[1]))]
        for choice, (most_arrivals, most_departures) in enumerate(choices, 1):
            limits.append(("arrival", int(period), choice, most_arrivals))
            limits.append(("departure", int(period), choice, most_departures))
    return Data(
        pd.DataFrame(flights, columns=["kind", "period", "flights"]),
        pd.DataFrame(limits, columns=["kind", "period", "choice", "limit"]),
    )


def names() -> list[str]:
    """Return the names of all problems."""
    found = []
    for archive in instances.names(HERE):
        with zipfile.ZipFile(instances.locate(HERE, archive)) as files:
            problems = sorted(filter(None, map(get_name, files.namelist())))
        found += [f"{archive}/{problem}" for problem in problems]
    return found


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for name in names():
        data = load(name)
        periods, choices = data.limits["period"].max(), data.limits["choice"].max()
        print(name, periods, data.flights["flights"].sum(), choices)
