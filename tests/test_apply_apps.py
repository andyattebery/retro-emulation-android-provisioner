from pathlib import Path

from reap.apk.inspect import ApkInfo
from reap.device.adb import InstallResult
from reap.errors import DeviceError
from reap.install.apply import apply_apps
from reap.install.plan import AppPlan
from reap.install.wanted import Want
from reap.state import DeviceState
from tests.fakes import FakeDevice


class Cache:
    def __init__(self):
        self.forgotten = []

    def forget(self, url):
        self.forgotten.append(url)


def app_plan(outcome, name="x.apk"):
    info = ApkInfo("org.example", 10, "1.0", 21, ("arm64-v8a",), ("k",), "sha")
    return AppPlan(Want("example", "pack", None, "org.example", False, None), outcome, "org.example", None, info, Path(name), "https://dl/x.apk")


def test_only_install_and_upgrade_are_carried_out(tmp_path):
    dev = FakeDevice()
    state = DeviceState.load(tmp_path / "state.json")
    results = apply_apps(dev, [app_plan("install"), app_plan("unchanged", "y.apk"), app_plan("blocked", "z.apk")], state, Cache())
    assert dev.installed == [Path("x.apk")]
    assert [(r.ok, r.message) for r in results] == [(True, "installed 1.0")]
    assert DeviceState.load(tmp_path / "state.json").data["apps"]["org.example"]["sha256"] == "sha"


def test_failure_is_reported_with_a_hint_and_not_recorded(tmp_path):
    dev = FakeDevice()
    dev.install_outputs["x.apk"] = InstallResult(False, "Failure [INSTALL_FAILED_DEPRECATED_SDK_VERSION: ...]")
    state = DeviceState.load(tmp_path / "state.json")
    (result,) = apply_apps(dev, [app_plan("install")], state, Cache())
    assert result.ok is False
    assert result.message.startswith("INSTALL_FAILED_DEPRECATED_SDK_VERSION: ")
    assert "never bypasses" in result.message
    assert state.data["apps"] == {}


def test_parse_failure_forgets_the_download(tmp_path):
    dev = FakeDevice()
    dev.install_outputs["x.apk"] = InstallResult(False, "Failure [INSTALL_PARSE_FAILED_NOT_APK: ...]")
    cache = Cache()
    apply_apps(dev, [app_plan("upgrade")], DeviceState.load(tmp_path / "s.json"), cache)
    assert cache.forgotten == ["https://dl/x.apk"]


def test_a_download_that_cannot_be_forgotten_fails_only_its_app(tmp_path):
    class StuckCache:
        def forget(self, url):
            raise PermissionError(13, "Permission denied")

    dev = FakeDevice()
    dev.install_outputs["x.apk"] = InstallResult(False, "Failure [INSTALL_PARSE_FAILED_NOT_APK: ...]")
    results = apply_apps(dev, [app_plan("upgrade"), app_plan("install", "y.apk")], DeviceState.load(tmp_path / "s.json"), StuckCache())
    assert [(r.ok, r.message) for r in results] == [
        (False, "INSTALL_PARSE_FAILED_NOT_APK: the downloaded file is damaged, and reap could not remove it "
                "from the cache (Permission denied); delete x.apk so the next run downloads it again"),
        (True, "installed 1.0"),
    ]


GONE = "adb: device 'FAKE1' not found"
LOST = f"FAKE1: `true` failed: {GONE}"


def lose_the_device(command):
    raise DeviceError(LOST)


def test_a_device_lost_after_an_install_keeps_what_was_done(tmp_path):
    dev = FakeDevice()
    dev.install_outputs["y.apk"] = InstallResult(False, GONE)
    dev.on("true", lose_the_device)
    results = apply_apps(dev, [app_plan("install"), app_plan("upgrade", "y.apk")], DeviceState.load(tmp_path / "s.json"), Cache())
    assert [(r.ok, r.message) for r in results] == [(True, "installed 1.0"), (False, LOST)]


def test_a_device_lost_on_the_first_install_attempts_no_other(tmp_path):
    dev = FakeDevice()
    dev.install_outputs["x.apk"] = InstallResult(False, GONE)
    dev.on("true", lose_the_device)
    plans = [app_plan("install"), app_plan("install", "y.apk"), app_plan("upgrade", "z.apk")]
    results = apply_apps(dev, plans, DeviceState.load(tmp_path / "s.json"), Cache())
    assert dev.installed == [Path("x.apk")]
    assert [(r.ok, r.message) for r in results] == [
        (False, LOST),
        (False, "not attempted: the device was lost"),
        (False, "not attempted: the device was lost"),
    ]


def test_a_failure_without_a_code_on_a_device_still_there_fails_only_its_app(tmp_path):
    dev = FakeDevice()
    dev.install_outputs["x.apk"] = InstallResult(False, "adb: failed to stat x.apk: No such file or directory")
    dev.on("true", lambda command: "")
    results = apply_apps(dev, [app_plan("install"), app_plan("install", "y.apk")], DeviceState.load(tmp_path / "s.json"), Cache())
    assert "true" in dev.commands
    assert [(r.ok, r.message) for r in results] == [
        (False, "install failed: adb: failed to stat x.apk: No such file or directory"),
        (True, "installed 1.0"),
    ]
