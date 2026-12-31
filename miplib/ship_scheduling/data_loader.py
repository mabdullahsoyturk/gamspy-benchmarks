"""Data of the ship problem: ships, drafts for each time slot, and tugs."""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from common.instances import locate

HERE = Path(__file__).parent


@dataclass
class Data:
    draft: np.ndarray  # in cm, one row for each time slot, 0 if a ship can't sail
    ships: pd.DataFrame  # columns: earliest, tonnes, incoming
    separation: np.ndarray  # slots between the ship in the row and the next one
    max_tugs: int
    tugs: list[list[tuple[int, int]]]  # for each ship: number of tugs, slots
    extra_time: np.ndarray  # slots that tugs need between two ships


def read_set(raw: dict) -> set[int]:
    """Read a set of numbers. A pair [3, 5] stands for 3, 4 and 5."""
    pairs = [entry if isinstance(entry, list) else [entry] * 2 for entry in raw["set"]]
    return {number for first, last in pairs for number in range(first, last + 1)}


def load(name: str = "3Ships") -> Data:
    raw = json.loads(locate(HERE, name).read_text())
    incoming = read_set(raw["IncomingShips"])
    ships = pd.DataFrame(
        {
            "earliest": raw["EarliestStartTimeSlotForShip"],
            "tonnes": raw["TonnesPerCmDraft"],
        },
        index=range(1, raw["NShips"] + 1),
    )
    ships["incoming"] = ships.index.isin(incoming)
    return Data(
        draft=np.array(raw["MaxSailingDraft_cm"]),
        ships=ships,
        separation=np.array(raw["MinSeparationTimeSlots"]),
        max_tugs=raw["NTugs"],
        tugs=[
            [(tugs, slots) for tugs, slots in zip(*pair, strict=True) if tugs]
            for pair in zip(
                raw["TugSetsPerShip"], raw["TugTurnaroundTimeSlots"], strict=True
            )
        ],
        extra_time=np.array(raw["ExtraTugAllowanceTimeSlots"]),
    )
