"""Instances of the low autocorrelated binary sequence problem.

An instance only has two numbers.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    length: int  # of the sequence
    window: int  # length of the parts that are compared with themselves


INSTANCES = {
    "autocorr_bern20-03": Data(20, 3),
    "autocorr_bern20-05": Data(20, 5),
    "autocorr_bern20-10": Data(20, 10),
    "autocorr_bern20-15": Data(20, 15),
    "autocorr_bern25-06": Data(25, 6),
    "autocorr_bern35-04": Data(35, 4),
}


def load(name: str = "autocorr_bern20-05") -> Data:
    return INSTANCES[name]
