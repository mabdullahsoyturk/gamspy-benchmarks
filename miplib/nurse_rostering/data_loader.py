"""Data of nurse rostering: a file from the nurse rostering competition of 2010."""

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from common.instances import locate

HERE = Path(__file__).parent
WEEKDAYS = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]


@dataclass
class Contract:
    """Limits for a nurse. Each unit above or below a limit costs one point."""

    shifts: tuple[int, int]  # fewest and most shifts in the whole time
    work: tuple[int, int]  # fewest and most days of work in a row
    free: tuple[int, int]  # fewest and most free days in a row
    weekends: int | None  # most weekends with work in a row
    patterns: list[int]  # numbers of the unwanted patterns


@dataclass
class Data:
    first_day: date
    days: int
    shifts: list[str]
    cover: dict[tuple[str, str], int]  # nurses for a weekday and a shift
    contracts: dict[str, Contract]  # contract of each nurse
    # Each pattern has one entry for each day: a weekday or "Any", and a shift, "Any"
    # shift, or "None" for a free day.
    patterns: list[list[tuple[str, str]]]
    days_off: list[tuple[str, int]]  # nurse and day, from 0
    shifts_off: list[tuple[str, str, int]]  # nurse, shift and day

    def get_weekday(self, day: int) -> str:
        return WEEKDAYS[(self.first_day + timedelta(day)).weekday()]


def load(name: str = "sprint02") -> Data:
    root = ET.parse(locate(HERE, name)).getroot()
    first, last = (
        date.fromisoformat(root.findtext(t)) for t in ("StartDate", "EndDate")
    )
    patterns, numbers = [], {}
    for pattern in root.find("Patterns"):
        numbers[pattern.get("ID")] = len(patterns)
        _check(pattern.get("weight") == "1", "pattern weight")
        entries = pattern.iter("PatternEntry")
        patterns.append([(e.findtext("Day"), e.findtext("ShiftType")) for e in entries])
    # This rule is the same as a pattern: a night shift and then a free weekend.
    night = len(patterns)
    patterns.append([("Friday", "N"), ("Saturday", "None"), ("Sunday", "None")])

    contracts = {}
    for contract in root.find("Contracts"):
        weekends = _limit(contract, "MaxConsecutiveWorkingWeekends")
        used = [numbers[p.text] for p in contract.find("UnwantedPatterns")]
        before_weekend = contract.find("NoNightShiftBeforeFreeWeekend")
        if before_weekend.text == "true":
            _check(before_weekend.get("weight") == "1", before_weekend.tag)
            used.append(night)
        contracts[contract.get("ID")] = Contract(
            _limits(contract, "NumAssignments"),
            _limits(contract, "ConsecutiveWorkingDays"),
            _limits(contract, "ConsecutiveFreeDays"),
            weekends,
            used,
        )
        _check(contract.findtext("WeekendDefinition") == "SaturdaySunday", "weekend")
        for rule in ("CompleteWeekends", "IdenticalShiftTypesDuringWeekend"):
            _check(contract.find(rule).get("weight") == "1", rule)
            _check(contract.findtext(rule) == "true", rule)
        for rule in ("TwoFreeDaysAfterNightShifts", "AlternativeSkillCategory"):
            _check(contract.findtext(rule) in ("false", None), rule)
        for rule in ("MinConsecutiveWorkingWeekends", "MaxWorkingWeekendsInFourWeeks"):
            _check(_limit(contract, rule) is None, rule)
    _check(len(root.find("Skills")) == 1, "several skills")
    for requests in ("DayOnRequests", "ShiftOnRequests"):
        _check(not len(root.find(requests) or []), requests)
    cover = {}
    for weekday in root.find("CoverRequirements"):
        _check(weekday.tag == "DayOfWeekCover", weekday.tag)
        for need in weekday.iter("Cover"):
            key = weekday.findtext("Day"), need.findtext("Shift")
            cover[key] = int(need.findtext("Preferred"))

    def get_day(request: ET.Element) -> int:
        _check(request.get("weight") == "1", "weight of a request")
        return (date.fromisoformat(request.findtext("Date")) - first).days

    return Data(
        first,
        (last - first).days + 1,
        [shift.get("ID") for shift in root.find("ShiftTypes")],
        cover,
        {
            n.get("ID"): contracts[n.findtext("ContractID")]
            for n in root.find("Employees")
        },
        patterns,
        [(r.findtext("EmployeeID"), get_day(r)) for r in root.find("DayOffRequests")],
        [
            (r.findtext("EmployeeID"), r.findtext("ShiftTypeID"), get_day(r))
            for r in root.find("ShiftOffRequests")
        ],
    )


def _limits(contract: ET.Element, rule: str) -> tuple[int, int]:
    limits = _limit(contract, f"Min{rule}"), _limit(contract, f"Max{rule}")
    _check(None not in limits, rule)
    return limits


def _limit(contract: ET.Element, rule: str) -> int | None:
    """Return the limit, or None if the contract doesn't have it."""
    element = contract.find(rule)
    if element.get("on") == "0" or element.get("weight") == "0":
        return None
    _check(element.get("weight") == "1", rule)
    return int(element.text)


def _check(known: bool, rule: str) -> None:
    if not known:
        raise ValueError(f"The model does not have this rule: {rule}")
