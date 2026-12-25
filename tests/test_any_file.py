"""Any file a person can have: an old encoding, mixed line endings, quotes around a path, a ZIP by its path, a folder that is far too big."""

import base64
import io
import random
import zipfile

import pytest
from starlette.testclient import TestClient
from test_first_use import BROKEN, cloud, engine  # noqa: F401 (pytest fixtures)

from islam_space_orchestrator import sources
from islam_space_orchestrator.api import web_app
from islam_space_orchestrator.sources import archive_files, decode, folder_files, left_out, open_source
from islam_space_orchestrator.terminal_home import open_location
from islam_space_orchestrator.workspace import Workspace, manifest

ARABIC = "# السعر الإجمالي\nx = 1\n"


@pytest.mark.parametrize(("raw", "text"), [
    (ARABIC.encode("utf-8"), ARABIC), (b"\xef\xbb\xbf" + ARABIC.encode("utf-8"), ARABIC),
    (b"\xff\xfe" + ARABIC.encode("utf-16-le"), ARABIC), (b"\xfe\xff" + ARABIC.encode("utf-16-be"), ARABIC), (b"", "")])
def test_text_is_read_in_its_own_encoding_and_written_back_the_same(raw, text):
    meta, read = manifest.describe(raw)
    assert read == text and manifest.encode(read, meta) == raw


def test_every_old_encoding_keeps_every_byte():
    for raw in ("# café ñ €\nx = 1\r\n".encode("cp1252"), "# سعر\nx = 1\n".encode("cp1256"), "# привет\n".encode("cp1251"),
                bytes(range(128, 256)) + b"\n"):
        meta, text = manifest.describe(raw)
        assert manifest.encode(text, meta, raw) == raw


@pytest.mark.parametrize("raw", [b"\x89PNG\r\n\x1a\n\0\0", bytes(range(256)), b"\xff\xfe\x00", b"a\x01\xe9"])
def test_data_that_is_not_text_is_never_taken_for_code(raw):
    assert decode(raw) is None


def test_new_letters_that_an_old_encoding_cannot_hold_are_explained():
    meta, text = manifest.describe("# caf\xe9\n".encode("cp1252"))
    with pytest.raises(ValueError, match="Save the file as UTF-8"):
        manifest.encode(text + "# 价格\n", meta)


def test_mixed_line_endings_stay_as_they_are():
    rng = random.Random(4)
    for _ in range(300):
        lines = [rng.choice("abc") for _ in range(rng.randint(2, 9))]
        ends = [rng.choice(["\n", "\r\n", "\r"]) for _ in lines]
        raw = "".join(map("".join, zip(lines, ends))).encode()
        meta, text = manifest.describe(raw)
        assert manifest.encode(text, meta, raw) == raw
        new = text.split("\n")
        new.insert(rng.randint(0, len(new) - 1), "new")
        result = manifest.encode("\n".join(new), meta, raw).decode()
        assert result.replace("\r\n", "\n").replace("\r", "\n") == "\n".join(new)
        if meta["newline"] == "mixed":  # Only the ending of the new line was added.
            assert len(result) - len(raw) in {4, 5}


@pytest.fixture
def folder(tmp_path):
    root = tmp_path / "متجري الأول"
    (root / "src").mkdir(parents=True)
    (root / "src" / "main.py").write_bytes(BROKEN.replace("\n", "\r\n", 1).encode())
    (root / "src" / "old.py").write_bytes("name = 'caf\xe9'\r\n".encode("cp1252"))
    (root / "data.txt").write_bytes(b"\0\1\2")
    (root / "huge.json").write_bytes(b" " * (sources.MAX_FILE + 1))
    return root


def test_a_folder_says_what_it_left_out(folder, engine):
    skipped = []
    name, kind, files, _ = open_source(f'"{folder}"', skipped=skipped)
    assert (name, kind, sorted(files)) == (folder.name, "local", ["src/main.py", "src/old.py"])
    assert left_out(skipped) == "2 files were left out: data.txt (not text), huge.json (larger than 4 MB)."
    _, note = open_location(engine, f'"{folder}"')
    assert "2 files. 2 files were left out" in note
    answer = TestClient(web_app(engine)).post("/api/projects", json={"source": "local", "location": f'"{folder}"'})
    assert answer.status_code == 201 and answer.json()["note"].startswith("2 files were left out")


def test_a_fix_is_saved_into_a_file_with_mixed_line_endings(folder, engine):
    disk = Workspace(engine.store)
    project = disk.link(str(folder))["project_id"]
    run = engine.start(project, "repair", "", False, False, background=False)
    assert run["status"] == "completed"
    preview = disk.preview(run["id"])
    disk.commit(preview["id"], preview["confirmation"])
    assert (folder / "src" / "main.py").read_bytes() == b"def total(items):\r\n    return sum(items)\n"
    assert (folder / "src" / "old.py").read_bytes() == "name = 'caf\xe9'\r\n".encode("cp1252")


def test_a_zip_opens_by_its_path_and_one_odd_file_does_not_stop_it(tmp_path, engine):
    path = tmp_path / "shop.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("app/main.py", BROKEN)
        archive.writestr("app/old.py", "# caf\xe9\n".encode("cp1252"))
        archive.writestr("app/picture.txt", b"\x89PNG\0")
        archive.writestr("app/con.py", "x = 1\n")
    skipped = []
    assert sorted(folder_files(str(path), skipped)[1]) == ["app/main.py", "app/old.py"]
    assert {item["path"]: item["reason"] for item in skipped} == {"app/picture.txt": "not text", "app/con.py": "unusual name"}
    answer = TestClient(web_app(engine)).post("/api/projects", json={"source": "local", "location": str(path)})
    assert answer.status_code == 201 and answer.json()["source"] == "archive"


@pytest.mark.parametrize("name", ["../out.py", "/out.py", "C:/out.py", "a/../../out.py"])
def test_a_zip_that_wants_to_leave_its_folder_is_refused(name):
    box = io.BytesIO()
    with zipfile.ZipFile(box, "w") as archive:
        archive.writestr("ok.py", "x = 1\n")
        archive.writestr(name, "x = 1\n")
    with pytest.raises(ValueError, match="Invalid workspace path"):
        archive_files(base64.b64encode(box.getvalue()).decode())


def test_chosen_files_in_an_old_encoding_reach_the_project_undamaged(engine):
    raw = "name = 'caf\xe9'\n".encode("cp1252")
    answer = TestClient(web_app(engine)).post("/api/projects", json={
        "source": "upload", "files": {"new.py": "x = 1\n"}, "encoded": {"old.py": base64.b64encode(raw).decode()}})
    assert engine.store.project(answer.json()["id"])["files"]["old.py"] == decode(raw)[0]


def test_a_folder_that_is_far_too_big_is_refused_quickly(folder, monkeypatch):
    monkeypatch.setattr(manifest, "MAX_SEEN", 3)
    with pytest.raises(ValueError, match="Choose the folder of one project"):
        folder_files(str(folder))
    monkeypatch.setattr(manifest, "MAX_SEEN", 50)
    monkeypatch.setattr(manifest, "MAX_EXPANDED", 10)
    with pytest.raises(ValueError, match="Choose the folder of one project"):
        folder_files(str(folder))
    with pytest.raises(ValueError, match="whole drive"):
        folder_files(folder.anchor)


def test_a_file_that_may_not_be_opened_is_left_out(folder, monkeypatch):
    real = manifest.read_stable

    def locked(path):
        if path.name == "old.py":
            raise PermissionError(13, "no", str(path))
        return real(path)
    monkeypatch.setattr(manifest, "read_stable", locked)
    skipped = []
    assert sorted(folder_files(str(folder), skipped)[1]) == ["src/main.py"]
    assert {"path": "src/old.py", "reason": "may not be opened"} in skipped
