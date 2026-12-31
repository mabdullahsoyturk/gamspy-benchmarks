import pytest

from ci.select_tests import select

A = "or_library/set_covering"
B = "tsplib/symmetric_tsp"


@pytest.fixture
def root(tmp_path):
    for model in (A, B):
        folder = tmp_path / model
        folder.mkdir(parents=True)
        (folder / f"test_{folder.name}.py").touch()
    return tmp_path


@pytest.mark.parametrize(
    ("changed", "expected"),
    [
        (["README.md", "docs/adr/0001.md"], []),
        ([f"{A}/gamspy_model.py"], [A]),
        ([f"{A}/data/scp41.txt", "README.md"], [A]),
        (["or_library/README.md"], []),
        ([f"{B}/README.md", f"{A}/README.md"], [A, B]),
        (["common/reference.py"], [A, B]),
        (["pyproject.toml"], [A, B]),
        ([".gitlab-ci.yml"], [A, B]),
        (["or_library/removed/gamspy_model.py"], []),
    ],
)
def test_select(root, changed, expected):
    assert select(changed, root) == ["tests", *expected]


def test_select_models_that_import_a_changed_one(root):
    # The second model imports from the first one, and the third one from the second.
    third = "cops/hanging_chain"
    (root / third).mkdir(parents=True)
    (root / third / "test_hanging_chain.py").write_text(
        "import pytest\n\nimport tsplib.symmetric_tsp.gamspy_model\n"
    )
    (root / B / "data_loader.py").write_text(
        "from or_library.set_covering.data_loader import (\n    load,\n)\n"
    )
    assert select([f"{A}/data_loader.py"], root) == ["tests", third, A, B]
    assert select([f"{B}/data_loader.py"], root) == ["tests", third, B]
    assert select([f"{third}/README.md"], root) == ["tests", third]


def test_select_models_that_import_a_removed_one(root):
    (root / B / "gamspy_model.py").write_text(
        "from or_library.removed.gamspy_model import build_model\n"
    )
    assert select(["or_library/removed/gamspy_model.py"], root) == ["tests", B]
