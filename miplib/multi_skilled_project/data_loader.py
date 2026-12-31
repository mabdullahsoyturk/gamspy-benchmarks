"""Data of the multi-skilled project scheduling problem.

Tasks, workers and skills are numbered from 1 in the file.
"""

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common.instances import locate

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    duration: pd.Series  # of each task
    need: pd.DataFrame  # number of workers, with a row for a task and a column a skill
    skills: dict[str, list[str]]  # skills of each worker
    order: list[tuple[str, str]]  # the second task starts after the first one ends


def read_set(parts: list) -> list[int]:
    """Return the numbers of a set, in which `[2, 5]` stands for 2, 3, 4, 5."""
    numbers = []
    for part in parts:
        first, last = part if isinstance(part, list) else (part, part)
        numbers += range(first, last + 1)
    return numbers


def load(name: str = "medium_02") -> Data:
    content = json.loads(locate(HERE, name).read_text())
    tasks = [f"task-{number}" for number in range(1, content["n_tasks"] + 1)]
    skills = [f"skill-{number}" for number in range(1, content["n_skills"] + 1)]
    return Data(
        duration=pd.Series(content["d"], tasks),
        need=pd.DataFrame(content["rr"], skills, tasks).T,
        skills={
            f"worker-{worker}": [f"skill-{number}" for number in read_set(known["set"])]
            for worker, known in enumerate(content["has_skills"], start=1)
        },
        order=[
            (task, f"task-{number}")
            for task, later in zip(tasks, content["suc"], strict=True)
            for number in read_set(later["set"])
        ],
    )
