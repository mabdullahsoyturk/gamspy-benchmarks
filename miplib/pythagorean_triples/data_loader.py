"""All Pythagorean triples up to a limit."""

from collections import Counter
from dataclasses import dataclass
from math import isqrt

Triple = tuple[int, int, int]


@dataclass(frozen=True)
class Data:
    triples: list[Triple]  # the triples that matter
    removed: list[tuple[Triple, int]]  # the other ones, each with its free number


def get_triples(limit: int) -> list[Triple]:
    """Return all numbers a < b < c up to the limit with a² + b² = c²."""
    return [
        (a, b, c)
        for a in range(1, limit)
        for b in range(a + 1, isqrt(limit**2 - a**2) + 1)
        if (c := isqrt(a**2 + b**2)) ** 2 == a**2 + b**2
    ]


def load(limit: int = 1000) -> Data:
    """Return the triples, and leave out the ones that don't matter.

    If a number is only in one triple, it is free: it can always get another color than
    one of the other two numbers. So this triple is removed. Then other numbers can be
    in only one triple, so this is repeated.
    """
    triples, removed = get_triples(limit), []
    while True:
        count = Counter(number for triple in triples for number in triple)
        free = {
            triple: number
            for triple in triples
            for number in triple
            if count[number] == 1
        }
        if not free:
            return Data(triples, removed)
        removed += free.items()
        triples = [triple for triple in triples if triple not in free]
