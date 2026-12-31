import pytest

from common import warehouse_location

# Two warehouses and three customers
FILE = " 2 3 \n 50 7500. \n 60 0. \n 10 \n 1.5 2.5 \n 20 \n 3 4 \n 30 \n 5 6 \n"


def read(tmp_path, text: str, **options) -> warehouse_location.Instance:
    path = tmp_path / "tiny.txt"
    path.write_text(text)
    return warehouse_location.read(path, **options)


def test_read(tmp_path):
    instance = read(tmp_path, FILE)
    assert instance.warehouses.to_numpy().tolist() == [[1, 50, 7500], [2, 60, 0]]
    assert instance.customers.to_numpy().tolist() == [[1, 10], [2, 20], [3, 30]]
    assert instance.costs.to_numpy().tolist() == [
        [1, 1, 1.5],
        [1, 2, 2.5],
        [2, 1, 3],
        [2, 2, 4],
        [3, 1, 5],
        [3, 2, 6],
    ]


def test_files_without_capacities(tmp_path):
    text = FILE.replace(" 50 ", " capacity ").replace(" 60 ", " capacity ")
    given = read(tmp_path, text, capacity=8000)
    assert given.warehouses["capacity"].tolist() == [8000, 8000]
    assert read(tmp_path, text).warehouses["capacity"].isna().all()
    with pytest.raises(ValueError, match="already contains capacities"):
        read(tmp_path, FILE, capacity=8000)


@pytest.mark.parametrize("text", [FILE + "9\n", FILE.removesuffix("6 \n")])
def test_files_that_do_not_match_their_header_are_rejected(tmp_path, text):
    with pytest.raises(ValueError, match="header"):
        read(tmp_path, text)
