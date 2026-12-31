"""Data of high school timetabling: an instance from Brazil in the XHSTT format."""

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common.instances import locate

HERE = Path(__file__).parent
IDLE_WEIGHT, DAY_WEIGHT = 3, 9


@dataclass
class Data:
    days: list[str]
    periods: int  # periods on each day
    # Columns teacher, class, periods (in a week) and doubles (wanted double lessons)
    courses: pd.DataFrame
    most_days: dict[str, int]  # wanted limit for the days of each teacher
    unavailable: list[tuple[str, str, int]]  # teacher or class, day and period


def load(name: str = "BrazilInstance1") -> Data:
    school = next(ET.parse(locate(HERE, name)).getroot().iter("Instance"))
    times = [
        time.get("Id").split("_") for time in school.iter("Time") if time.get("Id")
    ]
    days = list(dict.fromkeys(day for day, _ in times))
    periods = len(times) // len(days)
    if times != [[day, str(t)] for day in days for t in range(1, periods + 1)]:
        raise ValueError("The days have different periods")

    courses = {}
    for event in school.iter("Event"):
        if event.get("Id"):
            roles = {
                r.findtext("Role"): r.get("Reference") for r in event.iter("Resource")
            }
            length = int(event.findtext("Duration"))
            courses[event.get("Id")] = [roles["Teacher"], roles["Class"], length, 0]

    most_days, unavailable = {}, []
    for rule in school.find("Constraints"):
        references = [r.get("Reference") for r in rule.find("AppliesTo").iter()]
        references = [reference for reference in references if reference]
        weight = (
            0 if rule.findtext("Required") == "true" else int(rule.findtext("Weight"))
        )
        _check(rule.findtext("CostFunction") == "Linear", rule)
        match rule.tag:
            case "DistributeSplitEventsConstraint":
                _check(weight == 1 and rule.findtext("Duration") == "2", rule)
                for reference in references:
                    course = courses[reference.removeprefix("gr_")]
                    course[3] = int(rule.findtext("Minimum"))
            case "ClusterBusyTimesConstraint":
                # Two instances also charge a teacher who comes on too few days.
                _check(weight == DAY_WEIGHT, rule)
                _check(rule.findtext("Minimum") == "0", rule)
                limit = int(rule.findtext("Maximum"))
                most_days |= dict.fromkeys(references, limit)
            case "AvoidUnavailableTimesConstraint":
                _check(weight == 0, rule)
                for time in rule.find("Times"):
                    day, period = time.get("Reference").split("_")
                    unavailable += [(name, day, int(period)) for name in references]
            case "LimitIdleTimesConstraint":
                _check(weight == IDLE_WEIGHT, rule)
            case (
                "AssignTimeConstraint"
                | "SplitEventsConstraint"
                | "PreferTimesConstraint"
                | "SpreadEventsConstraint"
                | "AvoidClashesConstraint"
            ):
                # The instances in instances.csv have these rules in the same way.
                _check(weight == 0, rule)
            case _:
                _check(False, rule)
    columns = ["teacher", "class", "periods", "doubles"]
    frame = pd.DataFrame.from_dict(courses, "index", columns=columns)
    return Data(days, periods, frame, most_days, unavailable)


def _check(known: bool, rule: ET.Element) -> None:
    if not known:
        raise ValueError(f"The model does not have this rule: {rule.get('Id')}")
