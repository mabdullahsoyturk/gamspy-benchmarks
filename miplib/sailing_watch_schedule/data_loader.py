"""Data of the watch schedule: the numbers in the model file of Orlowski."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    sailors: int
    watches: int
    least: int  # sailors in a watch
    most: int  # sailors in a watch
    window: int  # number of watches in a row in which everybody needs breaks
    busy: int  # most watches of a sailor in this time


def load() -> Data:
    return Data(sailors=8, watches=28, least=2, most=3, window=6, busy=2)
