from collections import Counter

import gamspy as gp
import pytest

from common.reference import Published
from or_library.timetabling.data_loader import load
from or_library.timetabling.gamspy_model import build_model, get_timetable

NO_CLASHES = Published(
    0, "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/tableinfo.html", integer=True
)


def test_parser():
    # Examples from the description of the file format
    data = load("hdtt4")
    assert (data.size, data.periods, data.lessons["lessons"].sum()) == (4, 30, 120)
    lessons = data.lessons.set_index(["class", "teacher", "room"])["lessons"]
    assert lessons[3, 4, 1] == 6
    assert lessons[1, 2, 2] == 5
    assert (2, 1, 2) not in lessons  # zero in the file


@pytest.mark.parametrize(
    "name",
    [
        "hdtt4",
        *(
            pytest.param(name, marks=pytest.mark.download)
            for name in ("hdtt5", "hdtt6", "hdtt7", "hdtt8")
        ),
    ],
)
def test_timetabling(name):
    data = load(name)
    model = build_model(data)
    model.solve()
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)

    timetable = get_timetable(model)
    taught = Counter((c, t, r) for _, c, t, r in timetable)
    needed = data.lessons.set_index(["class", "teacher", "room"])["lessons"]
    assert taught == needed.to_dict()
    clashes = 0
    for column in (1, 2, 3):  # class, teacher, room
        busy = Counter((lesson[0], lesson[column]) for lesson in timetable)
        clashes += sum(count - 1 for count in busy.values())
    assert NO_CLASHES.matches(clashes)
