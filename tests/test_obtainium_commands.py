import io
import json
from urllib.parse import unquote

# Loaded before any test patches reap.state.now, so the sent_at check fails if the step binds `now` on import,
# even when this file runs alone (in a whole-suite run, other test files load it first).
import reap.obtainium.step
from reap import cli
from reap.obtainium.link import SCRIPT
from reap.pack.fetch import PACK_API
from reap.state import DeviceState
from tests.apkbuild import make_apk
from tests.fakenet import FakeWeb, Page
from tests.fakes import FakeAdb, InstallingDevice

OBTAINIUM = "dev.imranr.obtainium"
OBT = "https://github.com/ImranR98/Obtainium/releases/download/v1.6.17/app-arm64-v8a-release.apk"
PSP_PAGE = "https://www.ppsspp.example/download/"
APPS = [  # one app reap installs, one it doesn't, one track-only
    {"id": "org.ppsspp.ppsspp", "url": PSP_PAGE, "name": "PPSSPP", "overrideSource": "HTML", "preferredApkIndex": 0,
     "additionalSettings": json.dumps({"sortMethodChoice": "date", "customLinkFilterRegex": r"ppsspp\.apk$"})},
    {"id": "487343354", "url": "https://buildbot.example/stable/", "name": "RetroArch (AArch64)", "overrideSource": "HTML"},
    {"id": "904332840", "url": "https://github.com/RJNY/Obtainium-Emulation-Pack", "name": "Obtainium Emulation Pack",
     "overrideSource": "GitHub", "additionalSettings": json.dumps({"trackOnly": True})},
]
# With no ROM folder to pick, what an apply leaves to do is the import alone.
CONFIG = "systems:\n  sony_playstation_portable: {enabled: true}\nsettings: {folders: {roms: none}}\n"
NO_OBTAINIUM = CONFIG + "apps:\n  obtainium: {install: false}\n"


def web(tag="v7.19.0"):
    releases = [{"tag_name": "v1.6.17", "name": "v1.6.17", "published_at": "2026-09-13T00:00:00Z", "prerelease": False,
                 "draft": False, "assets": [{"name": "app-arm64-v8a-release.apk", "browser_download_url": OBT}]}]
    return FakeWeb({
        f"{PACK_API}/releases/latest": json.dumps({"tag_name": tag, "assets": [
            {"name": f"obtainium-emulation-pack-{tag}.json", "browser_download_url": "https://dl.example/pack.json"}]}),
        "https://dl.example/pack.json": json.dumps({"apps": APPS, "settings": {}}),
        PSP_PAGE: '<a href="/files/1_19_3/ppsspp.apk">dl</a>',
        "https://www.ppsspp.example/files/1_19_3/ppsspp.apk": Page(make_apk("org.ppsspp.ppsspp", 7)),
        "https://api.github.com/repos/ImranR98/Obtainium/releases?per_page=100": json.dumps(releases),
        OBT: Page(make_apk(OBTAINIUM, 3)),
    })


def device(**packages):
    dev = InstallingDevice(packages=packages)
    for prefix in ("appops set", "mkdir -p", "rm -f"):
        dev.on(prefix, lambda c: "")
    dev.on("appops get", lambda c: "REQUEST_INSTALL_PACKAGES: allow\n")
    dev.on("sh ", lambda c: "Starting: Intent { act=android.intent.action.VIEW }\n")
    return dev


def run(tmp_path, args, dev, w, config=CONFIG):
    (tmp_path / "config.yaml").write_text(config, encoding="utf-8")
    out = io.StringIO()
    code = cli.main(["--workspace", str(tmp_path), *args], adb=FakeAdb([dev]), out=out, http=w, ask=lambda q: True)
    return code, out.getvalue()


def sent(dev):
    """The apps in the link of the script reap pushed, or None if it pushed none."""
    script = dev.pushed.get(SCRIPT)
    if script is None:
        return None
    link = script.decode().split("-d '")[1].split("'")[0]
    return json.loads(unquote(link[len("obtainium://apps/"):]))


def state_file(tmp_path):
    return tmp_path / "var" / "devices" / "THOR0001" / "state.json"


def recorded(tmp_path):
    return DeviceState.load(state_file(tmp_path)).data["obtainium_import"]


def reason(text):
    """The line under the import line of the printed plan, which says why the pack is sent."""
    lines = text.splitlines()
    (index,) = [i for i, line in enumerate(lines) if line.startswith(f"  {'import':<16} pack ")]
    return lines[index + 1]


def because(why):
    return f"  {'':<16} {why}"


def test_apply_sends_the_whole_pack_as_published_and_exits_2(tmp_path, monkeypatch):
    monkeypatch.setattr("reap.state.now", lambda: "2026-10-13T17:00:00+00:00")
    dev = device()
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert code == 2, text
    assert reason(text) == because("not sent to this device before")  # apply prints its plan first
    assert sent(dev) == APPS
    # The send is the last thing reap starts on the device; afterwards it only reads Obtainium's firstInstallTime.
    assert dev.commands[-3:] == [f"sh {SCRIPT}", f"rm -f {SCRIPT}", f"dumpsys package {OBTAINIUM}"]
    assert "sent pack v7.19.0 to Obtainium. Tap Continue in its Import apps dialog; reap can't check that you did." in text
    assert recorded(tmp_path) == {  # the fake device's second new install, after PPSSPP's
        "tag": "v7.19.0", "obtainium_first_install_time": "2026-10-12 11:00:02",
        "sent_at": "2026-10-13T17:00:00+00:00",
    }


def test_not_sent_again_while_nothing_changed_and_sent_on_a_new_tag(tmp_path):
    dev = device()
    run(tmp_path, ["apply", "--yes"], dev, web())
    dev.pushed.clear()
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert (code, sent(dev)) == (0, None), text
    code, text = run(tmp_path, ["apply", "--yes"], dev, web(tag="v7.20.0"))
    assert (code, sent(dev)) == (2, APPS)
    assert reason(text) == because("the pack tag changed from v7.19.0")
    assert recorded(tmp_path)["tag"] == "v7.20.0"


def test_reimport_sends_the_same_tag_again(tmp_path):
    dev = device()
    run(tmp_path, ["apply", "--yes"], dev, web())
    dev.pushed.clear()
    code, text = run(tmp_path, ["apply", "--yes", "--reimport"], dev, web())
    assert (code, sent(dev)) == (2, APPS)
    assert reason(text) == because("--reimport")


def test_obtainium_gone_since_the_last_send_is_installed_and_sent_the_pack_again(tmp_path):
    dev = device()
    run(tmp_path, ["apply", "--yes"], dev, web())
    del dev.packages[OBTAINIUM], dev.dumpsys[OBTAINIUM]  # uninstalled, or the device was reset; reap's record stays
    dev.pushed.clear()
    code, text = run(tmp_path, ["plan"], dev, web())
    assert code == 2, text
    assert reason(text) == because("Obtainium isn't installed yet, and a new install starts with an empty app list")
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert (code, sent(dev)) == (2, APPS), text
    assert OBTAINIUM in dev.packages
    assert recorded(tmp_path)["obtainium_first_install_time"] == "2026-10-12 11:00:03"
    code, text = run(tmp_path, ["plan"], dev, web())
    assert code == 0, text


def test_obtainium_reinstalled_by_hand_is_sent_the_pack_again(tmp_path):
    dev = device()
    run(tmp_path, ["apply", "--yes"], dev, web())
    dev.dumpsys[OBTAINIUM] = "    versionName=1.0\n    firstInstallTime=2026-10-14 09:00:00\n"  # reinstalled outside reap
    dev.pushed.clear()
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert (code, sent(dev)) == (2, APPS), text
    assert reason(text) == because("Obtainium was reinstalled (its firstInstallTime changed), so its app list is empty")
    assert recorded(tmp_path)["obtainium_first_install_time"] == "2026-10-14 09:00:00"


def test_without_a_first_install_time_in_dumpsys_the_record_still_settles(tmp_path):
    dev = device(**{OBTAINIUM: 3})
    dev.dumpsys[OBTAINIUM] = "    versionName=1.0\n"
    run(tmp_path, ["apply", "--yes"], dev, web(), config=NO_OBTAINIUM)
    assert recorded(tmp_path)["obtainium_first_install_time"] == ""
    dev.pushed.clear()
    code, text = run(tmp_path, ["apply", "--yes"], dev, web(), config=NO_OBTAINIUM)
    assert (code, sent(dev)) == (0, None), text


def test_a_record_that_still_names_a_variant_is_no_reason_to_send_and_loses_it_on_the_next_write(tmp_path):
    dev = device()
    run(tmp_path, ["apply", "--yes"], dev, web())
    old = json.loads(state_file(tmp_path).read_text(encoding="utf-8"))  # as reap recorded it while the pack had two files
    old["pack"]["variant"] = old["obtainium_import"]["variant"] = "dual-screen"
    state_file(tmp_path).write_text(json.dumps(old), encoding="utf-8")
    dev.pushed.clear()
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert (code, sent(dev)) == (0, None), text
    code, text = run(tmp_path, ["apply", "--yes"], dev, web(tag="v8.0.1"))
    assert (code, sent(dev)) == (2, APPS), text
    assert reason(text) == because("the pack tag changed from v7.19.0")
    assert "variant" not in state_file(tmp_path).read_text(encoding="utf-8")


def test_without_obtainium_the_import_is_skipped_with_a_note(tmp_path):
    code, text = run(tmp_path, ["plan"], device(), web(), config=NO_OBTAINIUM)
    assert code == 2  # PPSSPP is still to install
    assert "Obtainium import skipped: Obtainium is not installed" in text


def test_obtainium_already_installed_still_gets_the_pack(tmp_path):
    dev = device(**{OBTAINIUM: 3})
    code, _ = run(tmp_path, ["apply", "--yes"], dev, web(), config=NO_OBTAINIUM)
    assert (code, sent(dev)) == (2, APPS)


def test_an_error_from_am_start_fails_and_records_nothing(tmp_path):
    dev = device()
    dev.on(f"sh {SCRIPT}", lambda c: "Error: Activity not started, unable to resolve Intent { ... }\n")
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert code == 1
    assert "FAIL  obtainium import: Error: Activity not started, unable to resolve Intent" in text
    assert recorded(tmp_path) is None
