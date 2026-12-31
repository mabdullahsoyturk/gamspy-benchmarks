import gzip

import pytest

from common import set_covering

# Three rows and two columns. Column 1 costs 5 and covers rows 1 and 2. Column 2 costs 7
# and covers rows 2 and 3.
BY_ROW = " 3 2 \n 5 7 \n 1 \n 1 \n 2 \n 1 2 \n 1 \n 2 \n"
BY_COLUMN = "3 2\n5 2 1 2\n7 2 2 3\n"


@pytest.mark.parametrize(
    ("text", "by_column"), [(BY_ROW, False), (BY_COLUMN, True)], ids=["row", "column"]
)
@pytest.mark.parametrize("compressed", [False, True])
def test_read(tmp_path, text, by_column, compressed):
    path = tmp_path / ("tiny.gz" if compressed else "tiny.txt")
    path.write_bytes(gzip.compress(text.encode()) if compressed else text.encode())
    instance = set_covering.read(path, by_column)
    assert instance.rows == [1, 2, 3]
    assert instance.costs.to_numpy().tolist() == [[1, 5], [2, 7]]
    covers = sorted(instance.covers.to_numpy().tolist())
    assert covers == [[1, 1], [2, 1], [2, 2], [3, 2]]


@pytest.mark.parametrize(
    "text",
    [BY_COLUMN + "9\n", BY_COLUMN.replace("2 3\n", "2 4\n")],
    ids=["long", "row"],
)
def test_files_that_do_not_match_their_header_are_rejected(tmp_path, text):
    path = tmp_path / "tiny.txt"
    path.write_text(text)
    with pytest.raises(ValueError, match="header"):
        set_covering.read(path, by_column=True)
