"""Data of the balanced groups problem: the attributes of all people."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent


@dataclass
class Data:
    groups: int
    people: pd.DataFrame  # one row for each person, one column for each attribute


def load(name: str = "assign1-5-8") -> Data:
    """Read an instance. Its name has the number of groups and the sample.

    A sample of 8 means that only every eighth person is used.
    """
    groups, sample = map(int, name.split("-")[1:])
    people = pd.read_csv(HERE / "data" / "people.csv", index_col="person")
    return Data(groups=groups, people=people[people.index % sample == 0])
