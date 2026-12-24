import pytest

from reap.cores import sideload as sideload_module
from reap.cores.sideload import ACTIVITY, STAGING, first_launch, sideload
from reap.errors import DeviceError
from tests.fakeretroarch import PACKAGE, retroarch_device


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(sideload_module, "sleep", lambda seconds: None)


def core_file(tmp_path):
    path = tmp_path / "snes9x-abc.so"
    path.write_bytes(b"\x7fELF core")
    return path


def test_first_launch_opens_then_force_stops():
    dev = retroarch_device()
    first_launch(dev, PACKAGE)
    assert dev.commands == [f"monkey -p {PACKAGE} -c android.intent.category.LAUNCHER 1", f"am force-stop {PACKAGE}"]


def test_successful_sideload(tmp_path):
    dev = retroarch_device()
    ok, message = sideload(dev, PACKAGE, core_file(tmp_path), "snes9x")
    staged = f"{STAGING}/snes9x_libretro_android.so"
    assert (ok, message) == (True, "installed")
    assert dev.pushed[staged] == b"\x7fELF core"
    assert f"am start -n {PACKAGE}/{ACTIVITY} --es LIBRETRO {staged}" in dev.commands
    assert "logcat -d -T '10-12 17:00:00.000' -s sideload:D" in dev.commands
    assert dev.commands[-2:] == [f"am force-stop {PACKAGE}", f"rm -f {staged}"]


def test_a_copy_that_has_started_is_given_time_to_finish(tmp_path):
    dev = retroarch_device()
    staged = f"{STAGING}/fbneo_libretro_android.so"
    reads = []

    def slow_copy(command):
        reads.append(command)
        done = f"I sideload: Running RetroArch with core /data/user/0/{PACKAGE}/cores/fbneo_libretro_android.so\n"
        return f"D sideload: Copying {staged} to /data/user/0/{PACKAGE}/cores\n" + (done if len(reads) > 80 else "")  # 20 s

    dev.on(f"logcat -d -T '10-12 17:00:00.000' -s sideload:D", slow_copy)
    assert sideload(dev, PACKAGE, core_file(tmp_path), "fbneo") == (True, "installed")


def test_the_previous_cores_success_line_does_not_count(tmp_path):
    dev = retroarch_device()
    assert sideload(dev, PACKAGE, core_file(tmp_path), "snes9x") == (True, "installed")
    dev.sideload_works = False  # the next core logs nothing, and the read still holds snes9x's lines
    ok, message = sideload(dev, PACKAGE, core_file(tmp_path), "gambatte")
    assert ok is False
    assert "logged nothing" in message


def test_a_failed_push_fails_the_core_with_its_own_message(tmp_path):
    dev = retroarch_device()

    def no_space(local, remote):
        raise DeviceError(f"FAKE1: push {local} -> {remote} failed: No space left on device")

    dev.push = no_space
    ok, message = sideload(dev, PACKAGE, core_file(tmp_path), "snes9x")
    assert ok is False
    assert message.startswith("could not stage the core") and "No space left" in message
    assert not any(c.startswith("am start") for c in dev.commands)
    assert dev.commands[-1] == f"rm -f {STAGING}/snes9x_libretro_android.so"


@pytest.mark.parametrize("refusal", ["error-line", "non-zero-exit"])
def test_a_refused_start_fails_the_core_with_its_own_message(tmp_path, refusal):
    dev = retroarch_device()

    def refuse(command):
        if refusal == "non-zero-exit":
            raise DeviceError(f"FAKE1: `{command}` failed: exit 255")  # what AdbDevice.shell raises
        return f"Starting: Intent {{ cmp={PACKAGE}/{ACTIVITY} }}\nError: Activity class {{...}} does not exist.\n"

    dev.on(f"am start -n {PACKAGE}/{ACTIVITY}", refuse)  # longer than the fake's own prefix, so it answers first
    ok, message = sideload(dev, PACKAGE, core_file(tmp_path), "snes9x")
    assert ok is False
    assert "refused to start" in message
    assert not any(c.startswith("logcat") for c in dev.commands)
    assert dev.commands[-2:] == [f"am force-stop {PACKAGE}", f"rm -f {STAGING}/snes9x_libretro_android.so"]
