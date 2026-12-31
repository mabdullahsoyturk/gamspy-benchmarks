import hashlib
import io
import tarfile
import zipfile

import pytest

from common import instances

CONTENT = b"3 4\n1 1 1 1\n"
SHA256 = hashlib.sha256(CONTENT).hexdigest()


@pytest.fixture
def url(tmp_path, monkeypatch):
    monkeypatch.setattr(instances, "INSTANCES", tmp_path / "instances")
    monkeypatch.delenv("CI", raising=False)
    source = tmp_path / "tiny.txt"
    source.write_bytes(CONTENT)
    return source.as_uri()


def test_downloads_once_and_reuses_the_file(url, tmp_path):
    path = instances.fetch(url, SHA256, "demo")
    (tmp_path / "tiny.txt").unlink()
    assert instances.fetch(url, SHA256, "demo") == path
    assert path.read_bytes() == CONTENT


def test_rejects_a_download_with_the_wrong_checksum(url):
    with pytest.raises(ValueError, match="Checksum mismatch"):
        instances.fetch(url, "0" * 64, "demo")
    assert not (instances.INSTANCES / "demo" / "tiny.txt").exists()


def test_rejects_a_local_file_that_changed(url):
    instances.fetch(url, SHA256, "demo").write_bytes(b"changed")
    with pytest.raises(ValueError, match="Checksum mismatch"):
        instances.fetch(url, SHA256, "demo")


def test_never_downloads_in_a_pipeline(url, monkeypatch):
    monkeypatch.setenv("CI", "true")
    with pytest.raises(RuntimeError, match="never download"):
        instances.fetch(url, SHA256, "demo")


@pytest.fixture
def problem(url, tmp_path, monkeypatch):
    monkeypatch.setattr(instances, "ROOT", tmp_path)
    folder = tmp_path / "library" / "problem"
    (folder / "data").mkdir(parents=True)
    (folder / "instances.csv").write_text(f"name,url,sha256\ntiny,{url},{SHA256}\n")
    return folder


def test_locate_downloads_an_instance_that_is_not_committed(problem):
    path = instances.locate(problem, "tiny")
    assert path == instances.INSTANCES / "library" / "problem" / "tiny.txt"
    assert instances.names(problem) == ["tiny"]


def test_locate_prefers_the_committed_file(problem):
    committed = problem / "data" / "tiny.txt"
    committed.write_bytes(CONTENT)
    assert instances.locate(problem, "tiny") == committed
    committed.write_bytes(b"changed")
    with pytest.raises(ValueError, match="Checksum mismatch"):
        instances.locate(problem, "tiny")


def test_locate_rejects_an_unknown_name(problem):
    with pytest.raises(ValueError, match="Unknown instance"):
        instances.locate(problem, "missing")


@pytest.fixture
def problem_with_archive(tmp_path, monkeypatch):
    monkeypatch.setattr(instances, "ROOT", tmp_path)
    monkeypatch.setattr(instances, "INSTANCES", tmp_path / "instances")
    monkeypatch.delenv("CI", raising=False)
    for name in ("j30_1.sm", "j30_2.sm"):
        (tmp_path / name).write_bytes(CONTENT)
    archive = tmp_path / "download.php"
    with tarfile.open(archive, "w:gz") as tar:
        for name in ("j30_1.sm", "j30_2.sm"):
            tar.add(tmp_path / name, name)
    folder = tmp_path / "library" / "problem"
    (folder / "data").mkdir(parents=True)
    checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
    url = f"{archive.as_uri()}?set=j30"
    (folder / "instances.csv").write_text(f"name,url,sha256\nj30*,{url},{checksum}\n")
    return folder


def test_locate_finds_an_instance_in_an_archive(problem_with_archive):
    path = instances.locate(problem_with_archive, "j30_2")
    folder = instances.INSTANCES / "library" / "problem"
    assert path == folder / "j30" / "j30_2.sm"
    assert path.read_bytes() == CONTENT
    assert instances.names(problem_with_archive) == ["j30_1", "j30_2"]
    for name in ("j30_3", "j30_", "j60_1"):
        with pytest.raises(ValueError, match="Unknown instance"):
            instances.locate(problem_with_archive, name)


def test_locate_does_not_need_the_archive_for_a_committed_file(
    problem_with_archive, monkeypatch
):
    monkeypatch.setenv("CI", "true")
    committed = problem_with_archive / "data" / "j30_1.sm"
    committed.write_bytes(CONTENT)
    assert instances.locate(problem_with_archive, "j30_1") == committed
    with pytest.raises(RuntimeError, match="never download"):
        instances.locate(problem_with_archive, "j30_2")


def add_archive(problem, pattern, filename, members):
    """Write an archive next to the problem, and add it to the list of instances."""
    archive = problem.parent / filename
    if filename.endswith(".zip"):
        with zipfile.ZipFile(archive, "w") as file:
            for name in members:
                file.writestr(name, CONTENT)
    else:
        with tarfile.open(archive, "w:gz") as tar:
            for name in members:
                info = tarfile.TarInfo(name)
                info.size = len(CONTENT)
                tar.addfile(info, io.BytesIO(CONTENT))
    checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
    with (problem / "instances.csv").open("a") as file:
        file.write(f"{pattern},{archive.as_uri()},{checksum}\n")


@pytest.mark.parametrize("filename", ["both.zip", "both.tgz"])
def test_archive_with_folders(problem_with_archive, filename):
    members = ["all/ReadMe.txt", "all/small/a_1.mod", "all/large/b_1.mod"]
    add_archive(problem_with_archive, "*.mod", filename, members)
    assert instances.names(problem_with_archive) == ["j30_1", "j30_2", "a_1", "b_1"]
    path = instances.locate(problem_with_archive, "b_1")
    folder = instances.INSTANCES / "library" / "problem"
    assert path == folder / "both" / "all" / "large" / "b_1.mod"
    assert path.read_bytes() == CONTENT
    for name in ("ReadMe", "a_1.mod", "c_1"):
        with pytest.raises(ValueError, match="Unknown instance"):
            instances.locate(problem_with_archive, name)


def test_several_archives_with_overlapping_patterns(problem):
    add_archive(problem, "*.mod", "first.zip", ["a.mod"])
    add_archive(problem, "*.mod", "second.zip", ["b.mod"])
    add_archive(problem, "c*.sm", "third.tgz", ["c1.sm", "c2.txt"])
    assert instances.names(problem) == ["tiny", "a", "b", "c1"]
    for name in ("a", "b", "c1"):
        assert instances.locate(problem, name).stem == name
    with pytest.raises(ValueError, match="Unknown instance"):
        instances.locate(problem, "c2")


def test_folders_are_not_instances(problem):
    add_archive(problem, "j60*", "folder.zip", ["j60/j60_1.sm"])
    assert instances.names(problem) == ["tiny", "j60_1"]
    with pytest.raises(ValueError, match="Unknown instance"):
        instances.locate(problem, "j60")


def test_committed_file_must_match_the_pattern(problem):
    add_archive(problem, "*.mod", "first.zip", ["a.mod"])
    (problem / "data" / "a.txt").write_bytes(b"something else")
    assert instances.locate(problem, "a").name == "a.mod"


def test_committed_files_come_before_all_archives(problem, monkeypatch):
    entry = (problem / "instances.csv").read_text().splitlines()[1]
    (problem / "instances.csv").write_text("name,url,sha256\n")
    add_archive(problem, "*.mod", "first.zip", ["a.mod"])
    add_archive(problem, "j60*", "second.zip", ["j60_1.sm", "j60_10.sm"])
    with (problem / "instances.csv").open("a") as file:
        file.write(entry + "\n")
    for name in ("j60_1.sm", "tiny.txt"):
        (problem / "data" / name).write_bytes(CONTENT)
    with monkeypatch.context() as patch:
        patch.setenv("CI", "true")
        for name in ("j60_1.sm", "tiny.txt"):
            path = instances.locate(problem, name.partition(".")[0])
            assert path == problem / "data" / name
        # A committed file whose name only starts the same is not the instance.
        (problem / "data" / "j60_1.sm").rename(problem / "data" / "j60_10.sm")
        with pytest.raises(RuntimeError, match="never download"):
            instances.locate(problem, "j60_1")


def test_unpacks_again_after_a_failure(problem, monkeypatch):
    add_archive(problem, "*.mod", "first.zip", ["a.mod", "b.mod"])

    def fail(self, path):
        self.extract("a.mod", path)
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(zipfile.ZipFile, "extractall", fail)
        with pytest.raises(OSError, match="disk full"):
            instances.names(problem)
    assert instances.names(problem) == ["tiny", "a", "b"]
