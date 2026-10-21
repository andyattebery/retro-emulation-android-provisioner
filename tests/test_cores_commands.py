import io
import json
import zlib

import pytest

# Loaded before any test patches reap.state.now, so the installed_at check fails if the step binds `now` on import,
# even when this file runs alone (in a whole-suite run, other test files load it first).
import reap.cores.step
from reap import cli
from reap.cores import sideload as sideload_module
from reap.cores.index import BUILDBOT
from reap.errors import DeviceError
from reap.state import DeviceState
from reap.pack.fetch import PACK_API
from tests.apkbuild import make_apk, make_zip
from tests.fakenet import FakeWeb, Page
from tests.fakeretroarch import PACKAGE, retroarch_device
from tests.fakes import FakeAdb

SO = b"\x7fELF snes9x core"
CRC = f"{zlib.crc32(SO) & 0xFFFFFFFF:08x}"
CONFIG = "apps:\n  obtainium: {install: false}\nsystems:\n  nintendo_snes: {enabled: true}\n"
WARNING = f"  {'warning':<16} installing cores closes RetroArch: save any game in progress first"


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(sideload_module, "sleep", lambda seconds: None)


def web(retroarch_certs=(b"cert-A",)):
    entry = {"id": "487343354", "url": "https://buildbot.example/stable/", "name": "RetroArch (AArch64)",
             "overrideSource": "HTML", "preferredApkIndex": 0,
             "additionalSettings": json.dumps({"sortMethodChoice": "date", "customLinkFilterRegex": r"RetroArch_aarch64\.apk$"})}
    return FakeWeb({
        f"{PACK_API}/releases/latest": json.dumps({"tag_name": "v7.19.0", "assets": [
            {"name": "obtainium-emulation-pack-v7.19.0.json", "browser_download_url": "https://dl.example/pack.json"}]}),
        "https://dl.example/pack.json": json.dumps({"apps": [entry]}),
        "https://buildbot.example/stable/": '<a href="/stable/1.22.2/android/RetroArch_aarch64.apk">x</a>',
        "https://buildbot.example/stable/1.22.2/android/RetroArch_aarch64.apk":
            Page(make_apk(PACKAGE, 1597175272, "1.22.2", certs=retroarch_certs)),
        f"{BUILDBOT}/arm64-v8a/.index-extended": f"2026-10-12 {CRC} snes9x_libretro_android.so.zip\n",
        f"{BUILDBOT}/arm64-v8a/snes9x_libretro_android.so.zip": Page(make_zip({"snes9x_libretro_android.so": SO})),
    })


def run(tmp_path, args, dev, w, config=CONFIG):
    (tmp_path / "config.yaml").write_text(config, encoding="utf-8")
    out = io.StringIO()
    code = cli.main(["--workspace", str(tmp_path), *args], adb=FakeAdb([dev]), out=out, http=w, ask=lambda q: True)
    return code, out.getvalue()


def test_apply_installs_retroarch_then_sideloads_the_core(tmp_path, monkeypatch):
    monkeypatch.setattr("reap.state.now", lambda: "2026-10-12T17:00:00+00:00")
    dev = retroarch_device(installed=False)
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert code == 0, text
    assert dev.pushed["/data/local/tmp/reap/snes9x_libretro_android.so"] == SO
    state = DeviceState.load(tmp_path / "var" / "devices" / "THOR0001" / "state.json").data
    assert state["cores"]["snes9x"]["crc"] == CRC
    assert state["cores"]["snes9x"]["installed_at"] == "2026-10-12T17:00:00+00:00"
    assert state["retroarch"]["first_install_time"] == "2026-10-12 11:00:00"
    assert "core snes9x (snes9x): installed" in text


def test_second_plan_shows_the_core_unchanged(tmp_path):
    dev = retroarch_device(installed=False)
    _, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert WARNING in text.splitlines()  # apply prints its plan first
    code, text = run(tmp_path, ["plan"], dev, web())
    assert code == 0, text
    assert "unchanged core" in text
    assert WARNING not in text.splitlines()


def test_reinstall_cores_sideloads_again(tmp_path):
    dev = retroarch_device(installed=False)
    run(tmp_path, ["apply", "--yes"], dev, web())
    dev.pushed.clear()
    code, _ = run(tmp_path, ["apply", "--yes", "--reinstall-cores"], dev, web())
    assert code == 0
    assert "/data/local/tmp/reap/snes9x_libretro_android.so" in dev.pushed


def test_blocked_retroarch_means_no_cores(tmp_path):
    dev = retroarch_device(installed=True)
    dev.packages[PACKAGE] = 1
    dev.on(f"pm path {PACKAGE}", lambda c: f"package:/data/app/x/{PACKAGE}-1/base.apk\n")
    dev.remote_files[f"/data/app/x/{PACKAGE}-1/base.apk"] = make_apk(PACKAGE, 1, certs=(b"play-store-key",))
    code, text = run(tmp_path, ["plan"], dev, web())
    assert code == 1
    assert "blocked" in text
    assert "cores: RetroArch is blocked, so no core can be installed" in text


def test_failed_retroarch_is_reported_as_failed_not_missing(tmp_path):
    w = web()
    w.pages["https://buildbot.example/stable/1.22.2/android/RetroArch_aarch64.apk"] = Page(b"", status=404)
    code, text = run(tmp_path, ["plan"], retroarch_device(installed=False), w)
    assert code == 1
    assert "cores: RetroArch failed: " in text
    assert "not in the plan" not in text


CORES = {"gambatte": b"\x7fELF gambatte", "mgba": b"\x7fELF mgba", "snes9x": b"\x7fELF snes9x"}  # installed in this order
CONFIG3 = (
    "apps:\n  obtainium: {install: false}\nsystems:\n"
    "  nintendo_snes: {enabled: true}\n  nintendo_game_boy: {enabled: true}\n  nintendo_game_boy_advance: {enabled: true}\n"
)


def crc(data):
    return f"{zlib.crc32(data) & 0xFFFFFFFF:08x}"


def three_core_web():
    w = web()
    w.pages[f"{BUILDBOT}/arm64-v8a/.index-extended"] = Page(
        "".join(f"2026-10-12 {crc(so)} {name}_libretro_android.so.zip\n" for name, so in CORES.items()).encode()
    )
    for name, so in CORES.items():
        w.pages[f"{BUILDBOT}/arm64-v8a/{name}_libretro_android.so.zip"] = Page(make_zip({f"{name}_libretro_android.so": so}))
    return w


def test_a_plan_that_installs_cores_warns_once_that_this_closes_retroarch(tmp_path):
    code, text = run(tmp_path, ["plan"], retroarch_device(installed=True), three_core_web(), config=CONFIG3)
    lines = text.splitlines()
    assert lines.count(WARNING) == 1
    assert lines[lines.index(WARNING) - 1] == f"  {'install core':<16} {'snes9x':<14} snes9x"  # after the last core line
    assert code == 2, text


def lose_after(dev, trigger):
    """Every shell and push fails once `trigger(command)` has been seen, as when adb loses the device. Returns the adb
    calls tried after that. (dev.on can't do this: a prefix the fake already answers keeps the fake's own handler.)"""
    real_shell, real_push = dev.shell, dev.push
    lost, tried = False, []

    def shell(command):
        nonlocal lost
        if lost:
            tried.append(command)
            raise DeviceError(f"FAKE1: `{command}` failed: adb: device 'FAKE1' not found")
        result = real_shell(command)
        if trigger(command):
            lost = True
        return result

    def push(local, remote):
        if lost:
            tried.append(f"push {remote}")
            raise DeviceError(f"FAKE1: push {local} -> {remote} failed: adb: device 'FAKE1' not found")
        return real_push(local, remote)

    dev.shell, dev.push = shell, push
    return tried


def test_a_device_lost_during_the_cores_stops_the_loop_and_reports_the_rest(tmp_path):
    dev, w = retroarch_device(installed=False), three_core_web()
    tried = lose_after(dev, lambda command: command.startswith("rm -f"))  # lost right after the first core
    code, text = run(tmp_path, ["apply", "--yes"], dev, w, config=CONFIG3)
    assert text.splitlines()[-4:] == [
        "  ok    core gambatte (gambatte): installed",
        "  FAIL  core mgba (mgba): FAKE1: `mkdir -p /data/local/tmp/reap` failed: adb: device 'FAKE1' not found",
        "  FAIL  core snes9x (snes9x): not attempted: the device was lost",
        "  FAIL  settings: FAKE1: `pm list packages --show-versioncode` failed: adb: device 'FAKE1' not found; "
        "stopped, so obtainium import did not run",
    ]
    # Nothing more is sent to the device in the cores step after the call that failed. The next step's adb call,
    # the pipeline's re-read of the installed packages, is what stops the device (docs/architecture.md#steps).
    assert tried == ["mkdir -p /data/local/tmp/reap", "pm list packages --show-versioncode"]
    assert f"{BUILDBOT}/arm64-v8a/snes9x_libretro_android.so.zip" not in [url for url, _headers in w.requests]
    state = DeviceState.load(tmp_path / "var" / "devices" / "THOR0001" / "state.json").data
    assert list(state["cores"]) == ["gambatte"]
    assert code == 1


def test_an_unreadable_core_index_fails_the_cores_step_not_the_device(tmp_path):
    dev, w = retroarch_device(installed=False), web()
    w.pages[f"{BUILDBOT}/arm64-v8a/.index-extended"] = Page(b"", status=503)
    code, text = run(tmp_path, ["apply", "--yes"], dev, w)
    lines = text.splitlines()
    index = f"{BUILDBOT}/arm64-v8a/.index-extended"
    assert f"  {'problem':<16} cores: could not read the core index for arm64-v8a: {index}: HTTP 503" in lines
    assert "  ok    retroarch: installed 1.22.2" in lines  # the apps step ran
    assert dev.pushed == {}
    assert code == 1


def test_a_core_update_held_back_by_updates_cores_says_why(tmp_path):
    dev = retroarch_device(installed=False)
    run(tmp_path, ["apply", "--yes"], dev, web())
    w = web()
    w.pages[f"{BUILDBOT}/arm64-v8a/.index-extended"] = Page(b"2026-10-13 0badc0de snes9x_libretro_android.so.zip\n")
    code, text = run(tmp_path, ["plan"], dev, w, config=CONFIG + "updates: {cores: false}\n")
    lines = text.splitlines()
    held = f"  update available core {'snes9x':<14} snes9x"
    assert lines[lines.index(held) + 1] == f"  {'':<16} {'':<14} updates.cores is off"
    assert WARNING not in lines
    assert code == 0, text


INSTALL_SNES9X = f"  {'install core':<16} {'snes9x':<14} snes9x"


def state_file(tmp_path):
    return tmp_path / "var" / "devices" / "THOR0001" / "state.json"


def test_a_reinstall_held_back_by_updates_cores_says_it_takes_the_current_build(tmp_path):
    dev = retroarch_device(installed=False)
    run(tmp_path, ["apply", "--yes"], dev, web())
    newer = b"\x7fELF snes9x core, a newer build"
    w = web()
    w.pages[f"{BUILDBOT}/arm64-v8a/.index-extended"] = Page(f"2026-10-13 {crc(newer)} snes9x_libretro_android.so.zip\n".encode())
    w.pages[f"{BUILDBOT}/arm64-v8a/snes9x_libretro_android.so.zip"] = Page(make_zip({"snes9x_libretro_android.so": newer}))
    config = CONFIG + "updates: {cores: false}\n"
    code, text = run(tmp_path, ["apply", "--yes", "--reinstall-cores"], dev, w, config=config)  # prints the plan first
    lines = text.splitlines()
    reason = "installs the buildbot's current build, not the recorded one (updates.cores is off)"
    assert lines[lines.index(INSTALL_SNES9X) + 1] == f"  {'':<16} {'':<14} {reason}"
    assert DeviceState.load(state_file(tmp_path)).data["cores"]["snes9x"]["crc"] == crc(newer)
    assert code == 0, text


OLD_TIME, NEW_TIME = "2026-10-12 11:00:00", "2026-10-13 09:00:00"


def reinstalled_retroarch(tmp_path):
    """reap recorded snes9x for the RetroArch installed at OLD_TIME; the device's RetroArch was installed at NEW_TIME."""
    record = {"snes9x": {"build": "snes9x", "crc": CRC, "installed_at": "2026-10-12T17:00:00+00:00"}}
    DeviceState(state_file(tmp_path), {"retroarch": {"first_install_time": OLD_TIME}, "cores": record}).save()
    return retroarch_device(installed=True, first_install_time=NEW_TIME)


def test_a_reinstalled_retroarch_drops_the_record_and_says_why(tmp_path, monkeypatch):
    monkeypatch.setattr("reap.state.now", lambda: "2026-10-13T17:00:00+00:00")
    dev = reinstalled_retroarch(tmp_path)
    code, text = run(tmp_path, ["plan"], dev, web())
    lines = text.splitlines()
    reason = "RetroArch was reinstalled (its firstInstallTime changed), so its cores are gone"
    assert lines[lines.index(INSTALL_SNES9X) + 1] == f"  {'':<16} {'':<14} {reason}"
    assert code == 2, text
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert code == 0, text
    assert dev.pushed["/data/local/tmp/reap/snes9x_libretro_android.so"] == SO
    state = DeviceState.load(state_file(tmp_path)).data
    assert state["retroarch"] == {"first_install_time": NEW_TIME}
    assert state["cores"] == {"snes9x": {"build": "snes9x", "crc": CRC, "installed_at": "2026-10-13T17:00:00+00:00"}}


def test_a_core_that_fails_after_a_retroarch_reinstall_keeps_no_old_entry(tmp_path):
    dev = reinstalled_retroarch(tmp_path)
    dev.sideload_works = False
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert "  FAIL  core snes9x (snes9x): the sideload logged nothing" in text
    assert code == 1, text
    code, text = run(tmp_path, ["plan"], dev, web())
    assert INSTALL_SNES9X in text.splitlines(), text  # with the old entry kept, the core would show as unchanged
    assert DeviceState.load(state_file(tmp_path)).data["cores"] == {}
