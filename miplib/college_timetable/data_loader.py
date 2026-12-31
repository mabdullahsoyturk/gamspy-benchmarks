"""Data of the timetable of a small college: courses, groups of students and rooms."""

from dataclasses import dataclass

# Course, periods in a week, professor, seats, type of room, and tie. A lab and a
# lecture with the same tie belong together. 0 means no tie.
LECTURES = {
    1: ("CALC1", 4, 1, 26, 19, 0),
    2: ("CALC1", 4, 1, 26, 19, 0),
    3: ("CALC1", 4, 1, 26, 19, 0),
    4: ("CALC1", 4, 2, 26, 19, 0),
    5: ("STAT2", 3, 2, 17, 19, 0),
    6: ("STAT2", 3, 2, 17, 19, 0),
    7: ("STAT2", 3, 3, 17, 19, 0),
    8: ("STAT2", 3, 3, 17, 19, 0),
    9: ("STAT2", 3, 3, 17, 19, 0),
    10: ("COMP1", 4, 4, 22, 19, 0),
    11: ("COMP1", 4, 4, 22, 19, 0),
    12: ("PHYS1", 3, 5, 21, 19, 2),
    14: ("PHYS1", 3, 5, 21, 19, 3),
    16: ("PHYS1", 3, 6, 21, 19, 4),
    18: ("PHYS1", 3, 7, 21, 19, 5),
    20: ("PHYS1", 3, 8, 21, 19, 6),
    22: ("PHYS2", 3, 8, 30, 19, 8),
    27: ("GEOM1", 3, 10, 20, 19, 0),
    28: ("GEOM1", 3, 11, 20, 19, 0),
    29: ("GEOM1", 3, 11, 20, 19, 0),
    30: ("ELEC1", 4, 12, 500, 5, 0),
    31: ("COMMON1", 1, 13, 500, 5, 0),
    32: ("PHED1", 1, 14, 19, 48, 0),
    33: ("PHED1", 1, 14, 19, 48, 0),
    34: ("PHED1", 1, 14, 19, 48, 0),
    35: ("CHEM1", 3, 15, 25, 19, 9),
    36: ("CHEM1", 3, 15, 25, 19, 10),
    37: ("CHEM1", 3, 16, 25, 19, 11),
    38: ("CHEM1", 3, 16, 25, 19, 12),
    47: ("ENGL1", 3, 18, 20, 11, 0),
    48: ("ENGL1", 3, 18, 20, 11, 0),
    49: ("ENGL1", 3, 18, 20, 11, 0),
}
LABS = {
    13: ("PHYS1LAB", 2, 5, 21, 44, 2),
    15: ("PHYS1LAB", 2, 6, 21, 44, 3),
    17: ("PHYS1LAB", 2, 6, 21, 44, 4),
    19: ("PHYS1LAB", 2, 6, 21, 44, 5),
    21: ("PHYS1LAB", 2, 8, 21, 44, 6),
    23: ("PHYS2LAB", 2, 9, 15, 44, 8),
    24: ("PHYS2LAB", 2, 9, 15, 44, 8),
    25: ("MATHLAB1", 4, 10, 15, 19, 0),
    26: ("MATHLAB1", 4, 10, 15, 19, 0),
    39: ("CHEM1LAB", 2, 15, 15, 42, 9),
    40: ("CHEM1LAB", 2, 15, 15, 42, 10),
    41: ("CHEM1LAB", 2, 15, 15, 42, 11),
    42: ("CHEM1LAB", 2, 16, 15, 43, 12),
    43: ("CHEM1LAB", 2, 16, 15, 43, 0),
    44: ("CHEM1LAB", 2, 16, 15, 43, 0),
    45: ("ENGR1LAB", 3, 17, 15, 22, 0),
    46: ("ENGR1LAB", 3, 17, 15, 22, 0),
}
# Lectures with a given time: day and period
FIXED = {
    30: [("M", 6), ("T", 6), ("W", 6), ("R", 6)],
    31: [("M", 5)],
}
# Number of rooms of each type
ROOMS = {5: 1, 11: 3, 19: 16, 22: 1, 42: 1, 43: 1, 44: 1, 48: 5}
# Number of students and their courses
GROUPS = {
    "1_1": (
        7,
        [
            "CALC1",
            "STAT2",
            "COMP1",
            "PHYS1",
            "PHYS1LAB",
            "MATHLAB1",
            "GEOM1",
            "ELEC1",
            "COMMON1",
            "PHED1",
        ],
    ),
    "1_2": (
        15,
        [
            "CALC1",
            "STAT2",
            "COMP1",
            "PHYS1",
            "PHYS1LAB",
            "MATHLAB1",
            "GEOM1",
            "ELEC1",
            "COMMON1",
            "PHED1",
        ],
    ),
    "2_1": (
        6,
        [
            "CALC1",
            "PHYS1",
            "PHYS1LAB",
            "STAT2",
            "CHEM1",
            "CHEM1LAB",
            "PHYS2",
            "PHYS2LAB",
            "ELEC1",
            "COMMON1",
        ],
    ),
    "2_2": (
        15,
        [
            "CALC1",
            "PHYS1",
            "PHYS1LAB",
            "STAT2",
            "CHEM1",
            "CHEM1LAB",
            "PHYS2",
            "PHYS2LAB",
            "ELEC1",
            "COMMON1",
        ],
    ),
    "3_1": (
        2,
        [
            "CALC1",
            "PHYS1",
            "PHYS1LAB",
            "GEOM1",
            "COMP1",
            "ENGR1LAB",
            "STAT2",
            "ELEC1",
            "COMMON1",
            "ENGL1",
        ],
    ),
    "3_2": (
        2,
        [
            "CALC1",
            "PHYS1",
            "PHYS1LAB",
            "GEOM1",
            "COMP1",
            "ENGR1LAB",
            "STAT2",
            "ELEC1",
            "COMMON1",
            "ENGL1",
        ],
    ),
    "3_3": (
        15,
        [
            "CALC1",
            "PHYS1",
            "PHYS1LAB",
            "GEOM1",
            "COMP1",
            "ENGR1LAB",
            "STAT2",
            "ELEC1",
            "COMMON1",
            "ENGL1",
        ],
    ),
    "4_1": (
        15,
        [
            "CALC1",
            "PHYS1",
            "PHYS1LAB",
            "PHED1",
            "CHEM1",
            "CHEM1LAB",
            "STAT2",
            "ELEC1",
            "COMMON1",
            "ENGL1",
        ],
    ),
    "5_1": (
        1,
        [
            "CALC1",
            "PHYS1",
            "PHYS1LAB",
            "GEOM1",
            "COMP1",
            "ENGR1LAB",
            "STAT2",
            "ELEC1",
            "COMMON1",
            "ENGL1",
            "MATHLAB1",
        ],
    ),
    "6_1": (
        2,
        [
            "MATHLAB1",
            "PHED1",
            "COMP1",
            "CHEM1",
            "CHEM1LAB",
            "STAT2",
            "ELEC1",
            "COMMON1",
            "ENGL1",
        ],
    ),
}
# Days on which professors want to be free
DAYS_OFF = {
    1: "M",
    2: "F",
    3: "M",
    4: "F",
    5: "M",
    6: "F",
    8: "M",
    9: "F",
    10: "M",
    11: "M",
    12: "F",
}
# Professors with a second job. Their free day is more important.
SECOND_JOB = [2, 13]


@dataclass
class Data:
    lectures: dict[int, tuple[str, int, int, int, int, int]]
    labs: dict[int, tuple[str, int, int, int, int, int]]
    fixed: dict[int, list[tuple[str, int]]]
    rooms: dict[int, int]
    groups: dict[str, tuple[int, list[str]]]
    days_off: dict[int, str]
    second_job: list[int]


def load(number: str = "4") -> Data:
    """Return the data with the first groups of students. There are 10 groups."""
    groups = dict(list(GROUPS.items())[: int(number)])
    return Data(LECTURES, LABS, FIXED, ROOMS, groups, DAYS_OFF, SECOND_JOB)
