"""Data of the reactor choice problem.

The numbers are from the model `kport` in the GAMS Model Library. Volumes and amounts
are in cubic meters, times in hours and costs in thousands of euros per week.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    volumes: list[tuple[float, float]]  # smallest and largest volume of each reactor
    demand: list[int]  # of each product in a week
    week: float = 168
    batch_time: float = 6  # for a batch of any product in any reactor
    least_filling: float = 0.4  # part of the volume that a batch must fill
    most_surplus: float = 1  # largest surplus as a part of the demand
    reactor_cost: float = 2.45  # for each reactor that is bought
    volume_cost: float = 0.97  # for a cubic meter, before the economies of scale
    scale_exponent: float = 0.5  # twice the volume costs 2 ** 0.5 times as much


INSTANCES = {
    "kport20": Data(
        volumes=[(102.14, 250), (176.07, 250)],
        demand=[
            *(2600, 2300, 1700, 530, 530, 280, 250, 230, 160, 90),
            *(70, 390, 250, 160, 100, 70, 50, 50, 50),
        ],
    ),
    "kport40": Data(
        volumes=[(20, 50), (52.5, 250), (151.25, 250)],
        demand=[
            *(2600, 2300, 450, 1200, 560, 530, 530, 140, 110, 110),
            *(10, 110, 90, 90, 90, 70, 50, 30, 10, 10),
            *(10, 190, 180, 70, 70, 40, 40, 40, 30, 20),
            *(20, 20, 10, 10, 10, 10, 10),
        ],
    ),
}


def load(name: str = "kport20") -> Data:
    """Load an instance by its name."""
    return INSTANCES[name]
