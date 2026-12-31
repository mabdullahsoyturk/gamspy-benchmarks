"""Print the test folders a merge request has to run, one per line.

Usage: python ci/select_tests.py <base commit>

The tests for the shared code always run. A model's tests run when a file changes in
its folder, or in the folder of a model that it imports, directly or through other
models. If shared code or the tooling changes, every model's tests run.
"""

import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
LIBRARIES = (
    "tsplib",
    "qaplib",
    "psplib",
    "or_library",
    "cops",
    "minlplib",
    "miplib",
)
SHARED = ("common", "ci", "conftest.py", "pyproject.toml", ".gitlab-ci.yml")


def select(changed: list[str], root: Path = ROOT) -> list[str]:
    models = {
        test.parent.relative_to(root).as_posix()
        for library in LIBRARIES
        for test in (root / library).rglob("test_*.py")
    }
    paths = [PurePosixPath(name) for name in changed]
    if any(path.parts[0] in SHARED for path in paths):
        return ["tests", *sorted(models)]
    touched = {parent.as_posix() for path in paths for parent in path.parents}
    # A model can import from a model that imports from the changed one.
    imports = {model: find_imports(root / model) for model in models}
    while more := {m for m in models - touched if imports[m] & touched}:
        touched |= more
    return ["tests", *sorted(models & touched)]


def find_imports(folder: Path) -> set[str]:
    """Return the folders that the files in this folder import from."""
    text = "\n".join(path.read_text(encoding="utf-8") for path in folder.glob("*.py"))
    names = re.findall(r"^\s*(?:from|import) (\w+)\.(\w+)", text, re.MULTILINE)
    return {"/".join(name) for name in names}


def changed_files(base: str) -> list[str]:
    # --no-renames lists both the old and the new path of a moved file.
    diff = ["git", "diff", "--name-only", "--no-renames", "-z", f"{base}...HEAD"]
    output = subprocess.run(diff, cwd=ROOT, check=True, capture_output=True).stdout
    return [name for name in output.decode().split("\0") if name]


if __name__ == "__main__":
    print("\n".join(select(changed_files(sys.argv[1]))))
