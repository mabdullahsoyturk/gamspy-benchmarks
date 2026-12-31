"""Data of the tournament breaks problem.

`schedules.csv` has the opponent of each team in each round. An instance is named by its
number of teams.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"


@dataclass(frozen=True)
class Data:
    teams: int
    games: pd.DataFrame  # one row for each team and round, with the opponent


def load(name: str = "sporttournament10") -> Data:
    teams = int(name.removeprefix("sporttournament"))
    schedules = pd.read_csv(DATA / "schedules.csv", index_col="teams")
    return Data(teams, schedules.loc[teams].reset_index(drop=True))
