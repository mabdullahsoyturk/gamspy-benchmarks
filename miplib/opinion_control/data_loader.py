"""Data of the opinion control problem: the benchmark campaign with 11 voters."""

from dataclasses import dataclass


@dataclass
class Data:
    start: list[float]  # opinions of the voters, in increasing order
    radius: float  # voters listen to opinions that aren't farther away than this
    target: tuple[float, float]  # opinions of convinced voters
    rounds: int


def load(rounds: str = "1") -> Data:
    return Data(
        start=[number / 10 for number in range(11)],
        radius=0.15,
        target=(0.375, 0.625),
        rounds=int(rounds),
    )
