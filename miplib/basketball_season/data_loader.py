"""Rules and given games of the basketball season of the Atlantic Coast Conference."""

from dataclasses import dataclass, field, replace

TEAMS = ["Clemson", "Duke", "FSU", "GT", "Maryland", "UNC", "NCSU", "Virginia", "Wake"]
ROUNDS = range(1, 19)
WEEKENDS = range(2, 19, 2)
# The second game of two teams is in the other round, at the other place.
MIRROR = {1: 8, 2: 9, 3: 12, 4: 13, 5: 14, 6: 15, 7: 16, 10: 17, 11: 18}


@dataclass
class Data:
    """Rules that not all instances have. All rules are off by default."""

    mirror: bool = False
    fair_weekends: bool = False
    # No team plays away against both strong teams in a row. No team has three games
    # in a row against the strong teams and the third one.
    strong: tuple[str, ...] = ()
    third_strong: tuple[str, ...] = ()
    # Pairs of teams, rounds, and fewest games that these pairs have in these rounds
    popular: list[tuple[list[tuple[str, str]], range, int]] = field(
        default_factory=list
    )
    # What a team can do in a round: home game (H), game away (A) or bye (B)
    allowed: dict[tuple[str, int], str] = field(default_factory=dict)


FEBRUARY = range(11, 19)
LAST = range(18, 19)
FINAL_GAMES = [
    ("Duke", "UNC"),
    ("Clemson", "GT"),
    ("NCSU", "Wake"),
    ("Maryland", "Virginia"),
]
INSTANCES = {"tight2": Data(), "tight4": Data(mirror=True, fair_weekends=True)}
INSTANCES["tight5"] = replace(
    INSTANCES["tight4"],
    strong=("Duke", "UNC"),
    third_strong=("Wake",),
    popular=[
        (FINAL_GAMES, LAST, 3),
        ([("Wake", "UNC")], FEBRUARY, 1),
        ([("Wake", "Duke")], FEBRUARY, 1),
        ([("GT", "UNC")], FEBRUARY, 1),
        ([("GT", "Duke")], FEBRUARY, 1),
        # Three games in given rounds. For Duke and UNC, the letters below say who plays
        # at home.
        ([("Clemson", "UNC")], range(2, 3), 1),
        ([("Duke", "UNC")], range(11, 12), 1),
        ([("Duke", "UNC")], LAST, 1),
    ],
    allowed={
        ("Wake", 1): "B",
        ("Clemson", 1): "H",
        ("FSU", 1): "H",
        ("GT", 1): "H",
        ("UNC", 1): "HA",
        ("Duke", 11): "A",
        ("Duke", 16): "B",
        ("Wake", 17): "A",
        ("Duke", 18): "H",
        ("Wake", 18): "H",
        ("FSU", 18): "HA",
        ("NCSU", 18): "HA",
        ("Clemson", 18): "HB",
        ("Maryland", 18): "HB",
    },
)


def load(name: str = "tight5") -> Data:
    """Return the rules of an instance: ``tight2``, ``tight4`` or ``tight5``."""
    return INSTANCES[name]
