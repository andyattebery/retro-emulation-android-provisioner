"""The record and the lock beside a device's state.json (docs/topics/library.md)."""

import json
import os
import signal
import subprocess
import sys

import pytest

from reap.errors import LibraryError
from reap.library import record


def test_a_report_is_laid_over_what_was_on_record_of_the_other_kinds(tmp_path, monkeypatch):
    days = iter(["2026-12-24T10:00:00+00:00", "2026-12-25T10:00:00+00:00"])
    monkeypatch.setattr(record, "now", lambda: next(days))
    record.save(tmp_path, {"system_files": 0, "games": 9}, speed=84.6)
    record.save(tmp_path, {"games": 5})
    got = record.load(tmp_path)
    assert {kind: (each.bytes, each.asked.day) for kind, each in got.kinds.items()} == {"system_files": (0, 24), "games": (5, 25)}
    assert got.speed == 85


@pytest.mark.parametrize("text", [None, "", "[]", "{}", '{"kinds": {"games": 5}, "speed": null}', '{"kinds": {}, "speed": "fast"}'])
def test_a_record_that_cant_be_read_is_empty(tmp_path, text):
    if text is not None:
        (tmp_path / "library.json").write_text(text)
    assert record.load(tmp_path) == record.Record()
    record.save(tmp_path, {"games": 5})
    assert record.load(tmp_path).kinds["games"].bytes == 5


def test_one_run_at_a_time_holds_the_lock(tmp_path, monkeypatch):
    monkeypatch.setattr(record, "sleep", lambda seconds: None)
    folder = tmp_path / "devices" / "X1"
    assert record.holder(folder) is None
    with record.hold(folder) as lock:
        assert lock is not None and record.holder(folder).startswith(f"begun by process {os.getpid()} at ")
        with record.hold(folder) as second:
            assert second is None
        assert record.holder(folder) is not None  # the second gave nothing up
    assert record.holder(folder) is None
    with record.hold(folder) as lock:
        assert lock is not None


def test_the_lock_goes_with_a_killed_process(tmp_path):
    script = "import sys, time\nfrom pathlib import Path\nfrom reap.library import record\n" \
             "with record.hold(Path(sys.argv[1])):\n    print('held', flush=True)\n    time.sleep(60)\n"
    other = subprocess.Popen([sys.executable, "-c", script, str(tmp_path)], stdout=subprocess.PIPE, text=True)
    try:
        assert other.stdout.readline() == "held\n"
        assert record.holder(tmp_path).startswith(f"begun by process {other.pid} at ")
    finally:
        other.send_signal(signal.SIGKILL)
        other.wait()
        other.stdout.close()
    assert json.loads((tmp_path / "library.lock").read_text())["pid"] == other.pid  # the file is still there, and means nothing
    assert record.holder(tmp_path) is None


def test_a_lock_that_cant_be_had_is_said(tmp_path):
    (tmp_path / "library.lock").mkdir()
    with pytest.raises(LibraryError, match="library.lock can't be written"):
        with record.hold(tmp_path):
            pass


def test_a_run_that_only_looks_doesnt_cancel_a_copy(tmp_path, monkeypatch):
    with open(tmp_path / "library.lock", "a+") as look:
        assert record._take(look, shared=True)
        monkeypatch.setattr(record, "sleep", lambda seconds: record._give(look))  # it's over a moment later
        with record.hold(tmp_path) as lock:
            assert lock is not None


def test_a_record_that_cant_be_written_ends_nothing(tmp_path):
    (tmp_path / "devices").write_text("a file where the folder should be")
    record.save(tmp_path / "devices", {"games": 5})
    assert record.load(tmp_path / "devices") == record.Record()


def test_the_lock_is_held_on_a_full_disk(tmp_path, monkeypatch):
    def full(*given):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(record.os, "write", full)
    with record.hold(tmp_path) as lock:
        assert lock is not None and record.holder(tmp_path) == "begun by another process"


def test_a_date_without_a_zone_is_one_like_the_others(tmp_path):
    (tmp_path / "library.json").write_text('{"kinds": {"games": {"asked": "2026-12-25T10:00:00", "left": 5}}, "speed": null}')
    record.save(tmp_path, {"artwork": 0})
    assert min(each.asked for each in record.load(tmp_path).kinds.values()).day == 25
