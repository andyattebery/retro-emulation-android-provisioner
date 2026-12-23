import io
import json
import re
from types import SimpleNamespace

import pytest

from reap import cli
from reap.commands import plan_apply
from reap.errors import DeviceError
from reap.obtainium.link import SCRIPT
from reap.pack.fetch import PACK_API
from reap.pipeline import default_steps
from reap.run import Outcome, StepPlan
from tests.apkbuild import make_apk
from tests.fakenet import FakeWeb, Page
from tests.fakes import FakeAdb, InstallingDevice, device_props

PPSSPP_PAGE = "https://www.ppsspp.example/download/"
PPSSPP_APK = "https://www.ppsspp.example/files/1_19_3/ppsspp.apk"


def pack_json():
    apps = [
        {"id": "org.ppsspp.ppsspp", "url": PPSSPP_PAGE, "name": "PPSSPP", "overrideSource": "HTML", "preferredApkIndex": 0,
         "additionalSettings": json.dumps({"sortMethodChoice": "date", "customLinkFilterRegex": r"ppsspp\.apk$"})},
        {"id": "dev.imranr.obtainium.fake", "url": "https://github.com/x/y", "name": "Unused", "overrideSource": "GitHub",
         "preferredApkIndex": 0, "additionalSettings": json.dumps({"sortMethodChoice": "date"})},
    ]
    return json.dumps({"apps": apps, "settings": {}})


def web(ppsspp_code=7, obtainium_code=3, ppsspp_min_sdk=21):
    releases = [{"tag_name": "v1.6.17", "name": "v1.6.17", "published_at": "2026-09-13T00:00:00Z", "prerelease": False, "draft": False,
                 "assets": [{"name": "app-arm64-v8a-release.apk", "browser_download_url": "https://github.com/ImranR98/Obtainium/releases/download/v1.6.17/app-arm64-v8a-release.apk"}]}]
    return FakeWeb({
        f"{PACK_API}/releases/latest": json.dumps({"tag_name": "v7.19.0", "assets": [
            {"name": "obtainium-emulation-pack-v7.19.0.json", "browser_download_url": "https://dl.example/pack.json"}]}),
        "https://dl.example/pack.json": pack_json(),
        PPSSPP_PAGE: '<a href="/files/1_19_3/ppsspp.apk">dl</a>',
        PPSSPP_APK: Page(make_apk("org.ppsspp.ppsspp", ppsspp_code, min_sdk=ppsspp_min_sdk)),
        "https://api.github.com/repos/ImranR98/Obtainium/releases?per_page=100": json.dumps(releases),
        "https://github.com/ImranR98/Obtainium/releases/download/v1.6.17/app-arm64-v8a-release.apk": Page(make_apk("dev.imranr.obtainium", obtainium_code)),
    })


def workspace(tmp_path, config="systems:\n  sony_playstation_portable: {enabled: true}\n"):
    (tmp_path / "config.yaml").write_text(config, encoding="utf-8")
    return tmp_path


def device(connection_id="FAKE1", serial="THOR0001"):
    dev = InstallingDevice(connection_id, device_props(**{"ro.serialno": serial}))  # grants take effect
    for prefix in ("mkdir -p", "rm -f"):
        dev.on(prefix, lambda c: "")
    dev.on("sh ", lambda c: "Starting: Intent { act=android.intent.action.VIEW }\n")
    return dev


def run(tmp_path, args, devices, web_, answers=()):
    out = io.StringIO()
    replies = list(answers)
    adb = FakeAdb(devices if isinstance(devices, list) else [devices])
    code = cli.main(["--workspace", str(tmp_path), *args], adb=adb, out=out, http=web_, ask=lambda q: replies.pop(0))
    return code, out.getvalue()


def test_plan_lists_changes_and_exits_2(tmp_path):
    code, text = run(workspace(tmp_path), ["plan"], device(), web())
    assert code == 2
    assert text.splitlines()[0] == "THOR0001 (AYN TestThor): pack v7.19.0"
    assert "install" in text and "ppsspp" in text and "org.ppsspp.ppsspp" in text
    assert PPSSPP_APK in text
    assert "grant" in text and "REQUEST_INSTALL_PACKAGES" in text


def test_apply_installs_and_a_second_plan_is_empty(tmp_path):
    dev = device()
    config = "systems:\n  sony_playstation_portable: {enabled: true}\nsettings: {folders: {roms: none}}\n"  # no folder to pick
    code, _ = run(workspace(tmp_path, config=config), ["apply", "--yes"], dev, web())
    assert code == 2
    assert len(dev.installed) == 2
    code, text = run(tmp_path, ["plan"], dev, web())  # Obtainium's app op, read back in apply, is still allow
    assert code == 0, text
    (ppsspp,) = [line for line in text.splitlines() if "org.ppsspp.ppsspp" in line]
    assert ppsspp.split()[0] == "unchanged" and ppsspp.endswith(f"from {PPSSPP_APK}")


def test_apply_asks_and_a_no_changes_nothing(tmp_path):
    dev = device()
    code, text = run(workspace(tmp_path), ["apply"], dev, web(), answers=[False])
    assert dev.installed == []
    assert "nothing changed" in text
    assert code == 2


def test_apply_with_stdin_closed_takes_it_as_a_no(tmp_path, monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    dev, out = device(), io.StringIO()
    code = cli.main(["--workspace", str(workspace(tmp_path)), "apply"], adb=FakeAdb([dev]), out=out, http=web())
    assert "nothing changed" in out.getvalue() and dev.installed == []
    assert code == 2


def test_a_no_to_a_plan_with_a_blocked_app_exits_1(tmp_path):
    dev = device()
    code, text = run(workspace(tmp_path), ["apply"], dev, web(ppsspp_min_sdk=40), answers=[False])
    assert "blocked" in text and "needs Android SDK 40; the device has 34" in text
    assert "nothing changed" in text and dev.installed == []
    assert code == 1


class Waits:
    """A step whose outcome waits on you, as the Obtainium import's tap does."""

    name = "waits"

    def plan(self, run, earlier):
        return StepPlan(self.name, lines=["  send something"], changes=True)

    def apply(self, run, plan, earlier):
        return [Outcome(True, "sent; tap Import on the device", pending=True)]


def test_an_outcome_that_waits_on_you_exits_2(tmp_path, monkeypatch):
    monkeypatch.setattr(plan_apply, "default_steps", lambda ctx, args: [Waits()])
    code, text = run(workspace(tmp_path), ["apply", "--yes"], device(), web())
    assert "ok    sent; tap Import on the device" in text
    assert code == 2


def test_a_failed_install_is_reported_and_not_granted(tmp_path):
    dev = device()
    dev.fail_packages["dev.imranr.obtainium"] = "INSTALL_FAILED_INSUFFICIENT_STORAGE"
    code, text = run(workspace(tmp_path), ["apply", "--yes"], dev, web())
    assert code == 1
    assert "ppsspp: installed" in text
    assert "obtainium: INSTALL_FAILED_INSUFFICIENT_STORAGE: the device is out of storage" in text
    assert "grant REQUEST_INSTALL_PACKAGES to dev.imranr.obtainium: not granted, because the app isn't installed" in text
    assert not any(c.startswith("appops set") for c in dev.commands)
    assert "FAIL  obtainium import: Obtainium isn't installed, so the pack was not sent" in text
    assert SCRIPT not in dev.pushed


RETROARCH_PAGE = "https://buildbot.example/stable/"
READ = "android.permission.READ_EXTERNAL_STORAGE"
WRITE = "android.permission.WRITE_EXTERNAL_STORAGE"


def test_a_failed_grant_fails_only_that_grant(tmp_path):
    web_ = web()
    entry = {"id": "487343354", "url": RETROARCH_PAGE, "name": "RetroArch (AArch64)", "overrideSource": "HTML",
             "additionalSettings": json.dumps({"customLinkFilterRegex": r"RetroArch_aarch64\.apk$"})}
    edit_pack(web_, lambda apps: apps.append(entry))
    web_.pages[RETROARCH_PAGE] = Page(b'<a href="RetroArch_aarch64.apk">get</a>')
    apk = make_apk("com.retroarch.aarch64", 1, target_sdk=28, permissions=((READ, None), (WRITE, None)))
    web_.pages[f"{RETROARCH_PAGE}RetroArch_aarch64.apk"] = Page(apk)
    dev = device()

    def refuse(command):
        raise DeviceError(f"FAKE1: `{command}` failed: java.lang.SecurityException: not allowed")

    dev.on(f"pm grant com.retroarch.aarch64 {READ}", refuse)  # WRITE is granted, and reads back granted
    config = "apps: {retroarch: {install: true}, obtainium: {install: false}}\n"
    code, text = run(workspace(tmp_path, config=config), ["apply", "--yes"], dev, web_)
    assert text.split("THOR0001:\n")[1].splitlines() == [
        "  ok    retroarch: installed 1.0",
        f"  FAIL  grant {READ} to com.retroarch.aarch64: "
        f"FAKE1: `pm grant com.retroarch.aarch64 {READ}` failed: java.lang.SecurityException: not allowed",
        f"  ok    granted {WRITE} to com.retroarch.aarch64",
    ]
    assert f"pm grant com.retroarch.aarch64 {WRITE}" in dev.commands
    assert code == 1


def test_extra_apk_supersedes_pack_app(tmp_path):
    ws = workspace(tmp_path)
    (ws / "extra-apks").mkdir()
    (ws / "extra-apks" / "ppsspp-gold.apk").write_bytes(make_apk("org.ppsspp.ppsspp", 9))
    code, text = run(ws, ["plan"], device(), web())
    assert code == 2
    assert "ppsspp-gold.apk" in text
    assert "replaced by extra-apks/ppsspp-gold.apk" in text
    (ppsspp,) = [line for line in text.splitlines() if "org.ppsspp.ppsspp" in line and "replaced" not in line]
    assert ppsspp.split()[:2] == ["install", "ppsspp"] and ppsspp.endswith("-> 9 (1.0)  from extra-apks/ppsspp-gold.apk")


def test_an_extra_takes_over_a_pack_app_whose_source_is_unreachable(tmp_path):
    ws = workspace(tmp_path)
    (ws / "extra-apks").mkdir()
    (ws / "extra-apks" / "ppsspp-gold.apk").write_bytes(make_apk("org.ppsspp.ppsspp", 9))
    web_ = web()
    web_.pages[PPSSPP_PAGE] = Page(status=403)
    code, text = run(ws, ["plan"], device(), web_)
    assert not [line for line in text.splitlines() if line.startswith(f"  {'problem':<16} ppsspp")]
    (ppsspp,) = [line for line in text.splitlines() if "org.ppsspp.ppsspp" in line and "replaced" not in line]
    assert ppsspp.split()[:2] == ["install", "ppsspp"] and ppsspp.endswith("-> 9 (1.0)  from extra-apks/ppsspp-gold.apk")
    assert f"  {'note':<16} ppsspp (org.ppsspp.ppsspp) is replaced by extra-apks/ppsspp-gold.apk" in text.splitlines()
    assert PPSSPP_PAGE not in [url for url, _headers in web_.requests]
    assert code == 2


@pytest.mark.parametrize("names, extras_line", [
    (["other.apk"], f"  {'install':<16} other.apk "),
    (["a.apk", "b.apk"], f"  {'problem':<16} a.apk and b.apk are both com.other.app; keep one in extra-apks/"),
], ids=["one-extra", "two-extras"])
def test_an_extra_never_replaces_an_app_blocked_because_its_pack_entry_points_at_a_different_app(tmp_path, names, extras_line):
    ws = workspace(tmp_path)
    (ws / "extra-apks").mkdir()
    for name in names:
        (ws / "extra-apks" / name).write_bytes(make_apk("com.other.app", 9))
    web_ = web()
    web_.pages[PPSSPP_APK] = Page(make_apk("com.other.app", 7))
    code, text = run(ws, ["plan"], device(), web_)
    lines = text.splitlines()
    assert "replaced by" not in text
    (ppsspp,) = [line for line in lines if line.split()[:2] == ["blocked", "ppsspp"]]
    assert ppsspp.split()[2] == "com.other.app"
    assert "the APK is com.other.app, not org.ppsspp.ppsspp; the pack entry now points at a different app" in text
    assert any(line.startswith(extras_line) for line in lines)
    assert code == 1


def replaced_before_download(ws, web_, dev):
    """take_over: the extra has ppsspp's expected package."""
    (ws / "extra-apks" / "ppsspp-gold.apk").write_bytes(make_apk("org.ppsspp.ppsspp", 9))
    dev.packages["org.ppsspp.ppsspp"] = 5
    return "org.ppsspp.ppsspp"


def replaced_after_download(ws, web_, dev):
    """settle_packages: ppsspp's entry may change its id, and now yields the extra's package."""
    edit_pack(web_, lambda apps: apps[0].update(allowIdChange=True))
    web_.pages[PPSSPP_APK] = Page(make_apk("com.other.app", 7))
    (ws / "extra-apks" / "ppsspp-gold.apk").write_bytes(make_apk("com.other.app", 9))
    dev.packages["com.other.app"] = 5
    return "com.other.app"


def replaced_after_a_download_blocked_for_sdk(ws, web_, dev):
    """settle_packages, as above, but the pack's APK also needs a newer SDK than the device has."""
    package = replaced_after_download(ws, web_, dev)
    web_.pages[PPSSPP_APK] = Page(make_apk(package, 7, min_sdk=40))
    return package


@pytest.mark.parametrize("replaced", [replaced_before_download, replaced_after_download, replaced_after_a_download_blocked_for_sdk])
def test_an_extra_that_replaces_a_held_app_is_held(tmp_path, replaced):
    ws = workspace(tmp_path, config="systems:\n  sony_playstation_portable: {enabled: true}\napps:\n  ppsspp: {hold: true}\n")
    (ws / "extra-apks").mkdir()
    dev, web_ = device(), web()
    dev.on("pm path", lambda c: "")  # signers unknown: an upgrade isn't blocked by the signer check
    package = replaced(ws, web_, dev)
    code, text = run(ws, ["apply", "--yes"], dev, web_)
    lines = text.splitlines()
    ppsspp = f"  {'update available':<16} {'ppsspp':<14} {package:<34} 5 -> 9 (1.0)  from extra-apks/ppsspp-gold.apk"
    assert lines[lines.index(ppsspp) + 1] == f"  {'':<16} {'':<14} held"
    assert [p.name for p in dev.installed if p.name == "ppsspp-gold.apk"] == []
    assert dev.packages[package] == 5


def test_two_extras_with_one_package_is_a_problem(tmp_path):
    ws = workspace(tmp_path, config="apps: {obtainium: {install: false}}\n")
    (ws / "extra-apks").mkdir()
    (ws / "extra-apks" / "a.apk").write_bytes(make_apk("org.same", 1))
    (ws / "extra-apks" / "b.apk").write_bytes(make_apk("org.same", 2))
    code, text = run(ws, ["plan"], device(), web())
    assert code == 1
    assert "a.apk and b.apk are both org.same" in text


def lose(command):
    raise DeviceError(f"FAKE1: `{command}` failed: adb: device 'FAKE1' not found")


def unresolvable(web_, dev):
    web_.pages[PPSSPP_PAGE] = Page(b"<p>no links today</p>")


def not_downloadable(web_, dev):
    web_.pages[PPSSPP_APK] = Page(status=404)


def not_an_apk(web_, dev):
    web_.pages[PPSSPP_APK] = Page(b"not an apk")


PPSSPP_BASE_APK = "/data/app/~~x/org.ppsspp.ppsspp-1/base.apk"


def signer_copy_corrupt(web_, dev):
    """The device answers, but the copy of the installed base.apk it hands over isn't an APK."""
    dev.packages["org.ppsspp.ppsspp"] = 5
    dev.on("pm path", lambda c: f"package:{PPSSPP_BASE_APK}\n")
    dev.remote_files[PPSSPP_BASE_APK] = b"not an apk"


PACK_URL = "https://dl.example/pack.json"


def edit_pack(web_, change):
    pack = json.loads(web_.pages[PACK_URL].body)
    change(pack["apps"])
    web_.pages[PACK_URL] = Page(json.dumps(pack).encode())


def dart_regex(web_, dev):
    """A named group in Dart's syntax, which Python's re doesn't accept."""
    settings = json.dumps({"sortMethodChoice": "date", "customLinkFilterRegex": r"(?<f>ppsspp)\.apk$"})
    edit_pack(web_, lambda apps: apps[0].update(additionalSettings=settings))


@pytest.mark.parametrize("breaks, problem", [
    (unresolvable, f"PPSSPP: no APK link on {PPSSPP_PAGE}"),
    (not_downloadable, f"{PPSSPP_APK}: HTTP 404"),
    (not_an_apk, ".apk: not a readable APK"),
    (signer_copy_corrupt, "org.ppsspp.ppsspp-5.apk: not a zip file"),
    # re.error is named PatternError from Python 3.13, and error before it.
    (dart_regex, f"PPSSPP: unexpected data in the pack entry or from its source ({re.error.__name__}: unknown extension ?<f"),
])
def test_an_error_planning_one_app_fails_only_that_app(tmp_path, breaks, problem):
    dev, web_ = device(), web()
    breaks(web_, dev)
    code, text = run(workspace(tmp_path), ["plan"], dev, web_)
    assert code == 1
    (line,) = [line for line in text.splitlines() if line.startswith(f"  {'problem':<16} ppsspp: ")]
    assert problem in line
    assert not any(line.split()[:2] == ["install", "ppsspp"] for line in text.splitlines())
    assert any(line.split()[:2] == ["install", "obtainium"] for line in text.splitlines())


def test_a_broken_apk_cache_fails_each_app_not_the_run(tmp_path):
    ws = workspace(tmp_path)
    (ws / "var" / "cache").mkdir(parents=True)
    (ws / "var" / "cache" / "apks").write_text("not a folder")
    code, text = run(ws, ["plan"], device(), web())
    problems = [line for line in text.splitlines() if line.startswith(f"  {'problem':<16} ")]
    for key in ("ppsspp", "obtainium"):  # the apps step goes on to the next app
        (line,) = [line for line in problems if line.startswith(f"  {'problem':<16} {key}: https://")]
        assert ": the APK cache can't be read or written (" in line
    assert code == 1


def test_a_broken_pack_cache_stops_the_device_not_the_run(tmp_path):
    ws = workspace(tmp_path)
    (ws / "var" / "cache").mkdir(parents=True)
    (ws / "var" / "cache" / "packs").write_text("not a folder")
    code, text = run(ws, ["plan"], device(), web())
    header, problem = text.splitlines()
    assert header == "THOR0001 (AYN TestThor)"
    assert problem.startswith(f"  {'problem':<16} the pack cache can't be read or written (")
    assert problem.endswith("; planning stopped, so nothing is applied to this device")
    assert code == 1


def test_a_pack_entry_without_an_id_is_skipped_with_a_note(tmp_path):
    web_ = web()
    edit_pack(web_, lambda apps: apps.append({"url": "https://github.com/x/z", "name": "No Id", "overrideSource": "GitHub"}))
    code, text = run(workspace(tmp_path), ["plan"], device(), web_)
    assert code == 2, text
    assert f"  {'note':<16} the pack's entry 3 (No Id) has no id, so reap skips it" in text.splitlines()
    assert any(line.split()[:2] == ["install", "ppsspp"] for line in text.splitlines())


def test_an_error_before_the_steps_stops_only_that_device(tmp_path):
    broken, fine = device("FAKE1", "THOR0001"), device("FAKE2", "THOR0002")
    broken.on("pm list packages", lose)
    code, text = run(workspace(tmp_path), ["plan", "--all"], [broken, fine], web())
    assert code == 1
    first, second = text.split("THOR0002 (AYN TestThor): pack v7.19.0\n")
    assert first.splitlines() == [
        "THOR0001 (AYN TestThor)",
        f"  {'problem':<16} FAKE1: `pm list packages --show-versioncode` failed: adb: device 'FAKE1' not found; "
        "planning stopped, so nothing is applied to this device",
    ]
    assert any(line.split()[:2] == ["install", "ppsspp"] for line in second.splitlines())


def path_lost(dev):
    dev.on("pm path", lose)
    return "`pm path org.ppsspp.ppsspp`"


def pull_lost(dev):
    def lose_pull(remote, local):
        raise DeviceError(f"FAKE1: pull {remote} failed: adb: device 'FAKE1' not found")

    dev.on("pm path", lambda c: f"package:{PPSSPP_BASE_APK}\n")
    dev.pull = lose_pull
    return f"pull {PPSSPP_BASE_APK}"


@pytest.mark.parametrize("lost", [path_lost, pull_lost])
def test_adb_losing_the_device_while_planning_an_app_stops_only_that_device(tmp_path, lost):
    broken, fine = device("FAKE1", "THOR0001"), device("FAKE2", "THOR0002")
    broken.packages["org.ppsspp.ppsspp"] = 5  # an upgrade, so the signer check asks the device
    command = lost(broken)
    code, text = run(workspace(tmp_path), ["plan", "--all"], [broken, fine], web())
    assert code == 1
    first, second = text.split("THOR0002 (AYN TestThor): pack v7.19.0\n")
    assert first.splitlines() == [
        "THOR0001 (AYN TestThor): pack v7.19.0",
        f"  {'problem':<16} apps: FAKE1: {command} failed: adb: device 'FAKE1' not found; "
        "planning stopped, so nothing is applied to this device",
    ]
    assert any(line.split()[:2] == ["install", "ppsspp"] for line in second.splitlines())


@pytest.mark.parametrize("content", ["{trunc", "[]"], ids=["not-json", "not-an-object"])
def test_a_corrupt_state_file_stops_only_that_device_and_names_it(tmp_path, content):
    ws = workspace(tmp_path)
    state = (ws / "var" / "devices" / "THOR0001" / "state.json").resolve()
    state.parent.mkdir(parents=True)
    state.write_text(content, encoding="utf-8")
    code, text = run(ws, ["plan", "--all"], [device("FAKE1", "THOR0001"), device("FAKE2", "THOR0002")], web())
    assert code == 1
    first, second = text.split("THOR0002 (AYN TestThor): pack v7.19.0\n")
    (problem,) = first.splitlines()[1:]
    assert problem.startswith(f"  {'problem':<16} {state}: reap's record of this device can't be read (")
    assert problem.endswith("; planning stopped, so nothing is applied to this device")
    assert any(line.split()[:2] == ["install", "ppsspp"] for line in second.splitlines())


def test_apply_parses_move_files():
    parser = cli.build_parser(cli.commands())
    moving, staying = parser.parse_args(["apply", "--move-files"]), parser.parse_args(["apply"])
    assert moving.move_files is True and staying.move_files is False
    [settings] = [step for step in default_steps(SimpleNamespace(http=None), moving) if step.name == "settings"]
    assert settings._move_files is True


def test_pack_resolve_shows_urls_without_installing(tmp_path):
    dev = device()
    code, text = run(workspace(tmp_path), ["pack", "--resolve"], dev, web())
    assert code == 0
    assert text.splitlines()[0] == "THOR0001: pack v7.19.0, 2 entries"
    assert "ppsspp" in text and PPSSPP_APK in text
    assert dev.installed == []
