"""Data of the flexible job shop problem.

Jobs, tasks and options are numbered from 1 in the file. An option is a machine that a
task can use, with its duration.
"""

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common.instances import locate

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    jobs: dict[str, list[str]]  # tasks of each job in their order
    options: pd.DataFrame  # columns task, machine, duration


def read_set(parts: list) -> list[int]:
    """Return the numbers of a set, in which `[2, 5]` stands for 2, 3, 4, 5."""
    numbers = []
    for part in parts:
        first, last = part if isinstance(part, list) else (part, part)
        numbers += range(first, last + 1)
    return numbers


def load(name: str = "easy01") -> Data:
    content = json.loads(locate(HERE, name).read_text())
    options = [
        (
            f"task-{task}",
            f"machine-{content['optt_mach'][number - 1]}",
            content["optt_dur"][number - 1],
        )
        for task, option in enumerate(content["optts"], start=1)
        for number in read_set(option["set"])
    ]
    return Data(
        jobs={
            f"job-{job}": [f"task-{task}" for task in read_set(tasks["set"])]
            for job, tasks in enumerate(content["tasks"], start=1)
        },
        options=pd.DataFrame(options, columns=["task", "machine", "duration"]),
    )
