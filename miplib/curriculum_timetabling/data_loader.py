"""Data of curriculum-based course timetabling: a file from the competition of 2007."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common.instances import locate

HERE = Path(__file__).parent


@dataclass
class Data:
    days: int
    periods: int  # periods on each day
    courses: pd.DataFrame  # columns teacher, lectures, days and students
    rooms: list[int]  # seats of each room
    curricula: dict[str, list[str]]  # courses of each curriculum
    unavailable: list[tuple[str, int, int]]  # course, day and period, both from 0


def load(name: str = "comp01") -> Data:
    header, courses, rooms, curricula, unavailable = {}, [], [], {}, []
    section = ""
    for line in locate(HERE, name).read_text().splitlines():
        words = line.split()
        if not words or words == ["END."]:
            continue
        if len(words) == 1:
            section = words[0]
        elif section == "":
            header[words[0]] = words[1]
        elif section == "COURSES:":
            courses.append((*words[:2], *map(int, words[2:])))
        elif section == "ROOMS:":
            rooms.append(int(words[1]))
        elif section == "CURRICULA:":
            curricula[words[0]] = words[2:]
        else:
            unavailable.append((words[0], int(words[1]), int(words[2])))
    columns = ["course", "teacher", "lectures", "days", "students"]
    return Data(
        int(header["Days:"]),
        int(header["Periods_per_day:"]),
        pd.DataFrame(courses, columns=columns).set_index("course"),
        rooms,
        curricula,
        unavailable,
    )
