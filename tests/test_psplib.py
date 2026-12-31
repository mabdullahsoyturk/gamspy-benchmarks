import pytest

from common import psplib

PROJECT = """\
************************************************************************
file with basedata            : tiny.bas
initial value random generator: 1
************************************************************************
projects                      :  1
jobs (incl. supersource/sink ):  4
horizon                       :  12
RESOURCES
  - renewable                 :  1   R
  - nonrenewable              :  1   N
  - doubly constrained        :  0   D
************************************************************************
PROJECT INFORMATION:
pronr.  #jobs rel.date duedate tardcost  MPM-Time
    1      2      0        5        4        5
************************************************************************
PRECEDENCE RELATIONS:
jobnr.    #modes  #successors   successors
   1        1          2           2   3
   2        2          1           4
   3        1          1           4
   4        1          0
************************************************************************
REQUESTS/DURATIONS:
jobnr. mode duration  R 1  N 1
------------------------------------------------------------------------
  1      1     0       0    0
  2      1     3       2    8
         2     7       0    5
  3      1     5       1    0
  4      1     0       0    0
************************************************************************
RESOURCEAVAILABILITIES:
  R 1  N 1
    4   10
************************************************************************
"""


def read(tmp_path, text: str) -> psplib.Project:
    path = tmp_path / "tiny.mm"
    path.write_text(text)
    return psplib.read(path)


def test_read(tmp_path):
    project = read(tmp_path, PROJECT)
    assert project.jobs == [1, 2, 3, 4]
    assert project.horizon == 12
    assert project.precedence.to_numpy().tolist() == [[1, 2], [1, 3], [2, 4], [3, 4]]
    assert project.modes.to_numpy().tolist() == [
        [1, 1, 0],
        [2, 1, 3],
        [2, 2, 7],
        [3, 1, 5],
        [4, 1, 0],
    ]
    assert project.usage.to_numpy().tolist() == [
        [2, 1, "R1", 2],
        [2, 1, "N1", 8],
        [2, 2, "N1", 5],
        [3, 1, "R1", 1],
    ]
    assert project.capacity.to_numpy().tolist() == [["R1", 4], ["N1", 10]]
    assert (project.renewable, project.nonrenewable) == (["R1"], ["N1"])


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("   1        1          2           2   3", "   1        1          2      2"),
        ("         2     7       0    5\n", ""),
        ("    4   10\n", "    4\n"),
        ("doubly constrained        :  0", "doubly constrained        :  1"),
    ],
    ids=["successor", "mode", "capacity", "doubly constrained"],
)
def test_incomplete_files_are_rejected(tmp_path, old, new):
    assert old in PROJECT
    with pytest.raises(ValueError):
        read(tmp_path, PROJECT.replace(old, new))
