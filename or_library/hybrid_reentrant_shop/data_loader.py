"""Read OR-Library hybrid reentrant shop instances into DataFrames.

All instances are in one zip archive of 27 files, with 50 instances each. A name such as
hrs-10_1-5 stands for the fifth instance in the file hrs-10_1.
"""

import re
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

from common import instances

HERE = Path(__file__).parent
ARCHIVE = "hrs"
INSTANCE = re.compile(
    r"Number of jobs: (\d+)\s+Number of machines: (\d+)\s+"
    r"Initialization time: (\d+)\s+"
    r"Setup times:([\d\s]+)"
    r"Processing times:([\d\s]+)"
)


@dataclass(frozen=True)
class Data:
    initialization: int  # time to initialize a job
    jobs: pd.DataFrame  # job, setup, processing: in the order of initialization


def load(name: str) -> Data:
    """Load an instance by name, such as hrs-10_1-5."""
    file, _, number = name.rpartition("-")
    if file not in files() or not number.isdigit():
        raise ValueError(f"Unknown instance {name}. Use a name such as hrs-10_1-5")
    found = load_file(file)
    if not 1 <= int(number) <= len(found):
        raise ValueError(f"Use {file}-1 to {file}-{len(found)}")
    return found[int(number) - 1]


def files() -> list[str]:
    """Return the names of all files in the archive."""
    with ZipFile(instances.locate(HERE, ARCHIVE)) as archive:
        return sorted(Path(name).stem for name in archive.namelist())


def load_file(file: str) -> list[Data]:
    """Load all instances in a file."""
    with ZipFile(instances.locate(HERE, ARCHIVE)) as archive:
        text = archive.read(f"{file}.txt").decode()
    found = []
    for job_count, machines, initialization, *times in INSTANCE.findall(text):
        setup, processing = ([int(time) for time in row.split()] for row in times)
        if not len(setup) == len(processing) == int(job_count) or machines != "2":
            raise ValueError(f"Instance {len(found) + 1} of {file} is not valid")
        jobs = pd.DataFrame(
            {
                "job": range(1, len(setup) + 1),
                "setup": setup,
                "processing": processing,
            }
        )
        found.append(Data(int(initialization), jobs))
    if len(found) != text.count("Number of jobs"):
        raise ValueError(f"Some instances of {file} have an unknown format")
    return found


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for file in files():
        found = load_file(file)
        print(file, len(found), {len(data.jobs) for data in found})
