"""The command that reads Obtainium's app list, run by a real shell on a folder like the device's."""

import json
import os
import shutil
import subprocess

import pytest

from reap.obtainium.applist import list_script, parse_list

PACKAGE = "dev.imranr.obtainium"
pytestmark = pytest.mark.skipif(shutil.which("sh") is None or os.name == "nt" or os.geteuid() == 0, reason="needs sh, and not as root")


@pytest.fixture
def data(tmp_path):
    yield tmp_path
    for folder, _folders, _files in os.walk(tmp_path):
        os.chmod(folder, 0o700)


def read(data):
    done = subprocess.run(["sh", "-c", list_script(PACKAGE, str(data))], capture_output=True, text=True, encoding="utf-8", check=True)
    return parse_list(done.stdout)


def entry(folder, id, **more):
    text = json.dumps({"id": id, "url": f"https://example.org/{id}", "additionalSettings": "{}", **more}, ensure_ascii=False)
    (folder / f"{id}.json").write_text(text, encoding="utf-8")


def test_every_entry_is_read_and_nothing_else(data):
    folder = data / PACKAGE / "files" / "app_data"
    folder.mkdir(parents=True)
    assert read(data).apps == {}  # the list is there, and empty
    entry(folder, "org.one", changeLog="a\u2028b\nc")
    entry(folder, "487343354")
    (folder / "org.two.json.123-0.tmp").write_text("{half")  # Obtainium writes here, then renames
    assert set(read(data).apps) == {"org.one", "487343354"}


def test_no_folder_is_told_from_one_the_shell_may_not_read(data):
    assert (read(data).apps, read(data).no_folder) == (None, True)
    (data / PACKAGE / "files").mkdir(parents=True)
    assert read(data).no_folder
    folder = data / PACKAGE / "files" / "app_data"
    folder.mkdir()
    entry(folder, "org.one")
    os.chmod(folder / "org.one.json", 0)
    assert (read(data).apps, read(data).no_folder) == (None, False)
    for closed in (folder, data / PACKAGE, data):
        os.chmod(closed, 0)
        assert (read(data).apps, read(data).no_folder) == (None, False), closed
        os.chmod(closed, 0o700)
