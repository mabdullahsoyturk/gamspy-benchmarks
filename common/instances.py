"""Find a problem's instance files, downloading those not committed to the repo.

Each problem lists its instances in ``instances.csv``, with the columns ``name``,
``url`` and ``sha256``. Committed instances are in its ``data`` folder.

A name with ``*`` stands for a tar or zip archive. The instances are all files in it
that match the pattern, such as ``j30*`` or ``*.mod``, also in folders.
"""

import csv
import hashlib
import os
import tarfile
import urllib.request
import zipfile
from fnmatch import fnmatchcase
from itertools import chain
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
INSTANCES = ROOT / ".instances"


def names(problem: Path) -> list[str]:
    """Return the names of all instances of the problem in this folder."""
    found = []
    for entry in _entries(problem):
        if "*" in entry["name"]:
            files = _find(_unpack(problem, entry), entry["name"])
            found += sorted(path.stem for path in files)
        else:
            found.append(entry["name"])
    return found


def locate(problem: Path, name: str) -> Path:
    """Return the path of an instance, downloading it if it is not committed."""
    archives = []
    for entry in _entries(problem):
        if entry["name"] == name:
            return _locate_file(problem, entry)
        if "*" in entry["name"] and fnmatchcase(name, Path(entry["name"]).stem):
            archives.append(entry)
    # These are generators, so an archive is only downloaded if no file is committed.
    committed = (_find(problem / "data", entry["name"]) for entry in archives)
    unpacked = (_find(_unpack(problem, entry), entry["name"]) for entry in archives)
    for path in chain.from_iterable(chain(committed, unpacked)):
        if path.stem == name:
            return path
    raise ValueError(f"Unknown instance {name}. See {problem / 'instances.csv'}")


def _locate_file(problem: Path, entry: dict[str, str]) -> Path:
    committed = problem / "data" / PurePosixPath(urlsplit(entry["url"]).path).name
    if committed.exists():
        _verify(committed.read_bytes(), entry["sha256"], str(committed))
        return committed
    return fetch(entry["url"], entry["sha256"], _folder(problem))


def _find(folder: Path, pattern: str) -> list[Path]:
    """Return the files that match the pattern, also those in folders."""
    files = folder.rglob(pattern, case_sensitive=True)
    return sorted(path for path in files if path.is_file())


def _unpack(problem: Path, entry: dict[str, str]) -> Path:
    """Download an archive if needed, and return the folder with its contents."""
    is_zip = urlsplit(entry["url"]).path.endswith(".zip")
    # A tar archive can come from a URL like "download.php?set=j30", so its name is the
    # start of the pattern, if there is one.
    start = entry["name"].partition("*")[0]
    filename = f"{start}.tgz" if start and not is_zip else ""
    archive = fetch(entry["url"], entry["sha256"], _folder(problem), filename)
    folder = archive.with_suffix("")
    if folder.exists():
        return folder
    # Rename the folder at the end, so that a failure never leaves half an archive.
    unfinished = folder.with_name(f"{folder.name}.unfinished")
    if is_zip:
        with zipfile.ZipFile(archive) as file:
            file.extractall(unfinished)
    else:
        with tarfile.open(archive) as tar:
            tar.extractall(unfinished, filter="data")
    return unfinished.rename(folder)


def _folder(problem: Path) -> str:
    return problem.resolve().relative_to(ROOT).as_posix()


def fetch(url: str, sha256: str, folder: str, filename: str = "") -> Path:
    """Return the local copy of an instance file, downloading it if needed.

    The file is stored in ``.instances/<folder>/``, by default under the name it has in
    the URL. Its checksum is verified on every call, so a changed or damaged file is
    never used silently.
    """
    filename = filename or PurePosixPath(urlsplit(url).path).name
    path = INSTANCES / folder / filename
    if path.exists():
        _verify(path.read_bytes(), sha256, str(path))
        return path

    if os.environ.get("CI"):
        raise RuntimeError(f"Pipelines never download instances: {url}")

    with urllib.request.urlopen(url, timeout=60) as response:
        content = response.read()
    _verify(content, sha256, url)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


def _entries(problem: Path) -> list[dict[str, str]]:
    with (problem / "instances.csv").open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def _verify(content: bytes, sha256: str, name: str) -> None:
    actual = hashlib.sha256(content).hexdigest()
    if actual != sha256:
        raise ValueError(f"Checksum mismatch for {name}: got {actual}, not {sha256}")
