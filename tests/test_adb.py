import subprocess
import sys

import pytest

from reap.device.adb import Adb, AdbEntry, MissingFile, parse_devices
from reap.errors import DeviceError
from tests.fakes import FakeDevice


def completed(returncode=0, stdout="", stderr=""):
    return subprocess.CompletedProcess([], returncode, stdout, stderr)


class Recorder:
    """A runner that records each argument list and replays canned results."""

    def __init__(self, *results):
        self.calls = []
        self._results = list(results)

    def __call__(self, args):
        self.calls.append(list(args))
        return self._results.pop(0) if self._results else completed()


def test_parse_devices_reads_states_and_skips_noise():
    output = (
        "* daemon not running; starting now at tcp:5037\n"
        "* daemon started successfully\n"
        "List of devices attached\n"
        "ABC123         device usb:1-1 product:x model:RP5 device:y transport_id:3\n"
        "192.168.1.5:41235 unauthorized transport_id:4\n"
        "\n"
    )
    assert parse_devices(output) == [
        AdbEntry("ABC123", "device", "usb:1-1 product:x model:RP5 device:y transport_id:3"),
        AdbEntry("192.168.1.5:41235", "unauthorized", "transport_id:4"),
    ]


def test_parse_devices_keeps_the_multi_word_no_permissions_state():
    output = (
        "List of devices attached\n"
        "0123456789ABCDEF       no permissions (missing udev rules? user is in the plugdev group); "
        "see [http://developer.android.com/tools/device.html] usb:1-1 transport_id:2\n"
        "(no serial number)     no permissions (user in plugdev group; are your udev rules wrong?); "
        "see [http://developer.android.com/tools/device.html] usb:1-2 transport_id:3\n"
    )
    assert [(e.connection_id, e.state) for e in parse_devices(output)] == [
        ("0123456789ABCDEF", "no permissions"),
        ("(no serial number)", "no permissions"),
    ]


def test_adb_that_cannot_run_is_a_device_error():
    def runner(args):
        raise PermissionError(13, "Permission denied", "adb")

    adb = Adb(runner=runner)
    assert adb.version() is None
    with pytest.raises(DeviceError, match="Permission denied"):
        adb.devices()


def test_adb_output_is_read_as_utf8_and_bad_bytes_never_crash():
    script = "import sys; sys.stdout.buffer.write('Álex\\n'.encode() + b'\\xff\\n')"
    assert Adb(executable=sys.executable).run("-c", script).stdout == "Álex\n�\n"


def test_missing_adb_is_reported_not_crashed():
    def runner(args):
        raise FileNotFoundError("adb")

    adb = Adb(runner=runner)
    assert adb.version() is None
    with pytest.raises(DeviceError, match="platform-tools"):
        adb.devices()


def test_version_is_the_first_line():
    adb = Adb(runner=Recorder(completed(stdout="Android Debug Bridge version 1.0.41\nVersion 36\n")))
    assert adb.version() == "Android Debug Bridge version 1.0.41"


def test_shell_targets_the_connection_id():
    rec = Recorder(completed(stdout="hello\n"))
    dev = Adb(runner=rec).device("ABC123")
    assert dev.shell("echo hello") == "hello\n"
    assert rec.calls == [["adb", "-s", "ABC123", "shell", "echo hello"]]


def test_shell_failure_names_the_command():
    dev = Adb(runner=Recorder(completed(returncode=1, stderr="boom"))).device("ABC123")
    with pytest.raises(DeviceError, match="echo hi"):
        dev.shell("echo hi")


def test_install_reports_the_failure_code(tmp_path):
    apk = tmp_path / "a.apk"
    apk.write_bytes(b"x")
    rec = Recorder(
        completed(
            returncode=1,
            stdout="Performing Streamed Install\n",
            stderr="adb: failed to install a.apk: Failure [INSTALL_FAILED_UPDATE_INCOMPATIBLE: "
            "Existing package com.x signatures do not match newer version; ignoring!]\n",
        )
    )
    result = Adb(runner=rec).device("ABC123").install(apk)
    assert rec.calls == [["adb", "-s", "ABC123", "install", "-r", str(apk)]]
    assert result.ok is False
    assert result.failure_code == "INSTALL_FAILED_UPDATE_INCOMPATIBLE"


def test_install_success_has_no_failure_code(tmp_path):
    apk = tmp_path / "a.apk"
    apk.write_bytes(b"x")
    result = Adb(runner=Recorder(completed(stdout="Performing Streamed Install\nSuccess\n"))).device("X").install(apk)
    assert result.ok is True
    assert result.failure_code is None


def test_push_and_pull_failures_raise(tmp_path):
    dev = Adb(runner=Recorder(completed(returncode=1, stderr="no space"), completed(returncode=1, stderr="no file"))).device("X")
    with pytest.raises(DeviceError, match="no space"):
        dev.push(tmp_path / "a", "/data/local/tmp/reap/a")
    with pytest.raises(DeviceError, match="no file"):
        dev.pull("/data/app/x/base.apk", tmp_path / "base.apk")


class FakeProc:
    """A Popen stand-in: lines to yield, and whether it was ended."""

    def __init__(self, lines):
        self.stdout = iter(lines)
        self.ended = False

    def poll(self):
        return 0 if self.ended else None

    def terminate(self):
        self.ended = True

    def wait(self, timeout=None):
        return 0

    def kill(self):
        self.ended = True


def test_stream_runs_the_command_under_timeout_and_ends_it_when_closed():
    spawned, proc = [], FakeProc(["0001 0130 00000001\n", "0000 0000 00000000\n", "0001 0130 00000000\n"])

    def spawner(args):
        spawned.append(list(args))
        return proc

    dev = Adb(runner=Recorder(), spawner=spawner).device("ABC123")
    lines = dev.stream("getevent /dev/input/event7 2>&1", 15)
    assert spawned == [["adb", "-s", "ABC123", "shell", "timeout 15 getevent /dev/input/event7 2>&1"]]  # started before the first read
    assert next(lines) == "0001 0130 00000001"
    lines.close()
    assert proc.ended
    proc = FakeProc(["a\n", "b\n"])
    assert list(Adb(runner=Recorder(), spawner=spawner).device("X").stream("getevent x", 1)) == ["a", "b"] and proc.ended


def test_read_checks_the_file_exists_then_uses_exec_out():
    answer, texts, binaries = ["yes\n"], [], []

    def runner(args):
        texts.append(list(args))
        assert args[-2:] == ["shell", "[ -f '/a b' ] && [ -r '/a b' ] && echo yes || echo no"]  # a file reap can read
        return completed(stdout=answer[0])

    def binary_runner(args):
        binaries.append(list(args))
        assert args[-2:] == ["exec-out", "cat '/a b'"]
        return subprocess.CompletedProcess(args, 0, b"\xff\x00", b"")

    dev = Adb(runner=runner, binary_runner=binary_runner).device("ABC123")
    assert dev.read("/a b") == b"\xff\x00"
    assert binaries == [["adb", "-s", "ABC123", "exec-out", "cat '/a b'"]]
    answer[0] = "no\n"
    with pytest.raises(MissingFile):
        dev.read("/a b")
    assert len(binaries) == 1  # exec-out never ran for the missing file
    assert issubclass(MissingFile, DeviceError)


def test_read_fails_when_exec_out_does():
    answer = completed(stdout="yes\n")
    failed = subprocess.CompletedProcess([], 1, b"", b"error: device offline")
    dev = Adb(runner=Recorder(answer), binary_runner=lambda args: failed).device("X")
    with pytest.raises(DeviceError, match="device offline"):
        dev.read("/sdcard/x.cfg")


def test_exists_asks_the_shell():
    rec = Recorder(completed(stdout="yes\n"), completed(stdout="no\n"))
    dev = Adb(runner=rec).device("X")
    assert dev.exists("/storage/emulated/0/Save Files") is True
    assert dev.exists("/storage/emulated/0/nope") is False
    assert rec.calls == [
        ["adb", "-s", "X", "shell", "[ -e '/storage/emulated/0/Save Files' ] && echo yes || echo no"],
        ["adb", "-s", "X", "shell", "[ -e /storage/emulated/0/nope ] && echo yes || echo no"],
    ]


def test_the_fake_device_reads_pushes_moves_copies_removes_and_makes_folders(tmp_path):
    dev = FakeDevice()
    dev.remote_files["/sdcard/a/x.cfg"] = b"old"
    assert dev.read("/sdcard/a/x.cfg") == b"old" and dev.reads == ["/sdcard/a/x.cfg"]
    with pytest.raises(MissingFile):
        dev.read("/sdcard/a/y.cfg")
    assert dev.exists("/sdcard/a") and dev.exists("/sdcard/a/x.cfg") and not dev.exists("/sdcard/ab")
    dev.shell("mkdir -p '/sdcard/Save Files'")
    assert dev.exists("/sdcard/Save Files") and "/sdcard/Save Files" in dev.remote_dirs
    local = tmp_path / "x.cfg"
    local.write_bytes(b"new")
    dev.push(local, "/sdcard/a/x.cfg.reap-tmp")
    assert dev.pushed["/sdcard/a/x.cfg.reap-tmp"] == b"new" == dev.remote_files["/sdcard/a/x.cfg.reap-tmp"]
    dev.shell("mv -f /sdcard/a/x.cfg.reap-tmp /sdcard/a/x.cfg")
    assert dev.remote_files == {"/sdcard/a/x.cfg": b"new"} and dev.deleted == ["/sdcard/a/x.cfg"]  # replaced
    local.write_bytes(b"newer")
    dev.push(local, "/sdcard/a/x.cfg.reap-tmp")
    dev.shell("cp /sdcard/a/x.cfg.reap-tmp /sdcard/a/x.cfg")
    assert dev.remote_files == {"/sdcard/a/x.cfg": b"newer", "/sdcard/a/x.cfg.reap-tmp": b"newer"}
    assert dev.deleted == ["/sdcard/a/x.cfg"]  # written into, not replaced
    dev.shell("rm -f /sdcard/a/x.cfg.reap-tmp")
    dev.shell("rm -f /sdcard/a/gone.cfg")  # not there: nothing to remove, as on a device
    assert dev.remote_files == {"/sdcard/a/x.cfg": b"newer"} and dev.deleted == ["/sdcard/a/x.cfg", "/sdcard/a/x.cfg.reap-tmp"]
    with pytest.raises(AssertionError, match="unexpected shell command"):
        dev.shell("rm -rf /sdcard")
    with pytest.raises(AssertionError, match="unexpected shell command"):  # reap copies without -f
        dev.shell("cp -f /sdcard/a/x.cfg /sdcard/a/y.cfg")
