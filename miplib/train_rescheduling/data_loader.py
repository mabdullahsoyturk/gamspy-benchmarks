"""Data of the train problem: the timetable, the delay and the passengers."""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from common.instances import locate

HERE = Path(__file__).parent


@dataclass
class Data:
    planned: np.ndarray  # departures, one row for each train
    travel: list[int]  # minutes to the next station
    delayed: int  # number of the train, starting from 1
    delay_start: int
    delay: int  # minutes
    first_passenger: list[int]  # time at which people start to arrive at the station
    passengers: list[int]  # people who arrive at the station each minute
    capacity: int  # of a train
    latest: int  # end of the day


def load(name: str = "instance.6") -> Data:
    raw = json.loads(locate(HERE, name).read_text())
    return Data(
        planned=np.array(raw["scheduledDeparture"]),
        travel=raw["distance"],
        delayed=raw["delayTrain"],
        delay_start=raw["delayTime"],
        delay=raw["delayDuration"],
        first_passenger=raw["passengerStart"],
        passengers=raw["passengerFlow"],
        capacity=raw["capacity"],
        latest=raw["maxTime"],
    )
