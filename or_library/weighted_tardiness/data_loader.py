"""Read OR-Library weighted tardiness problems into DataFrames.

Each file has 125 problems. A name such as wt40-3 stands for the third one in wt40.
"""

from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent
PROBLEMS = 125


def load(name: str) -> pd.DataFrame:
    """Load a problem by name, such as wt40-3.

    The columns are job, time, weight and due.
    """
    file, _, number = name.partition("-")
    problems = load_file(file)
    if not number.isdigit() or not 1 <= int(number) <= PROBLEMS:
        raise ValueError(f"Use {file}-1 to {file}-{PROBLEMS}")
    return problems[int(number) - 1]


def load_file(file: str) -> list[pd.DataFrame]:
    """Load all problems in a file."""
    path = instances.locate(HERE, file)
    numbers = [int(word) for word in path.read_text().split()]
    jobs = int(file.removeprefix("wt"))  # the file itself doesn't contain this number
    if len(numbers) != PROBLEMS * 3 * jobs:
        raise ValueError(f"{path.name} doesn't have {PROBLEMS} problems of {jobs} jobs")
    problems = []
    for start in range(0, len(numbers), 3 * jobs):
        # First the times of all jobs, then their weights, then their due dates
        times, weights, dues = (
            numbers[start + k * jobs : start + (k + 1) * jobs] for k in range(3)
        )
        problems.append(
            pd.DataFrame(
                {
                    "job": range(1, jobs + 1),
                    "time": times,
                    "weight": weights,
                    "due": dues,
                }
            )
        )
    return problems


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for file in instances.names(HERE):
        found = load_file(file)
        print(file, len(found), {len(problem) for problem in found})
