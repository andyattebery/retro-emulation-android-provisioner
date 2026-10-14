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

OBT = "https://github.com/ImranR98/Obtainium/releases/download/v1.6.17/app-arm64-v8a-release.apk"
PSP_PAGE = "https://www.ppsspp.example/download/"
APPS = [  # one app reap installs, one it doesn't, one track-only
    {"id": "org.ppsspp.ppsspp", "url": PSP_PAGE, "name": "PPSSPP", "overrideSource": "HTML", "preferredApkIndex": 0,
     "additionalSettings": json.dumps({"sortMethodChoice": "date", "customLinkFilterRegex": r"ppsspp\.apk$"})},
    {"id": "487343354", "url": "https://buildbot.example/stable/", "name": "RetroArch (AArch64)", "overrideSource": "HTML"},
    {"id": "904332840", "url": "https://github.com/RJNY/Obtainium-Emulation-Pack", "name": "Obtainium Emulation Pack",
     "overrideSource": "GitHub", "additionalSettings": json.dumps({"trackOnly": True})},
]
CONFIG = "systems:\n  sony_playstation_portable: {enabled: true}\n"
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
        OBT: Page(make_apk("dev.imranr.obtainium", 3)),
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


def recorded(tmp_path):
    return DeviceState.load(tmp_path / "var" / "devices" / "THOR0001" / "state.json").data["obtainium_import"]


def test_apply_sends_the_whole_pack_as_published_and_exits_2(tmp_path, monkeypatch):
    monkeypatch.setattr("reap.state.now", lambda: "2026-10-13T17:00:00+00:00")
    dev = device()
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert code == 2, text
    assert sent(dev) == APPS
    assert dev.commands[-2:] == [f"sh {SCRIPT}", f"rm -f {SCRIPT}"]
    assert "sent pack v7.19.0 to Obtainium. Tap Import on the device; reap can't check that you did." in text
    assert recorded(tmp_path) == {"tag": "v7.19.0", "sent_at": "2026-10-13T17:00:00+00:00"}


def test_sent_again_only_when_the_tag_changes(tmp_path):
    dev = device()
    run(tmp_path, ["apply", "--yes"], dev, web())
    dev.pushed.clear()
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert (code, sent(dev)) == (0, None), text
    code, _ = run(tmp_path, ["apply", "--yes"], dev, web(tag="v7.20.0"))
    assert (code, sent(dev)) == (2, APPS)
    assert recorded(tmp_path)["tag"] == "v7.20.0"


def test_reimport_sends_the_same_tag_again(tmp_path):
    dev = device()
    run(tmp_path, ["apply", "--yes"], dev, web())
    dev.pushed.clear()
    code, _ = run(tmp_path, ["apply", "--yes", "--reimport"], dev, web())
    assert (code, sent(dev)) == (2, APPS)


def test_without_obtainium_the_import_is_skipped_with_a_note(tmp_path):
    code, text = run(tmp_path, ["plan"], device(), web(), config=NO_OBTAINIUM)
    assert code == 2  # PPSSPP is still to install
    assert "Obtainium import skipped: Obtainium is not installed" in text


def test_obtainium_already_installed_still_gets_the_pack(tmp_path):
    dev = device(**{"dev.imranr.obtainium": 3})
    code, _ = run(tmp_path, ["apply", "--yes"], dev, web(), config=NO_OBTAINIUM)
    assert (code, sent(dev)) == (2, APPS)


def test_an_error_from_am_start_fails_and_records_nothing(tmp_path):
    dev = device()
    dev.on(f"sh {SCRIPT}", lambda c: "Error: Activity not started, unable to resolve Intent { ... }\n")
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert code == 1
    assert "FAIL  obtainium import: Error: Activity not started, unable to resolve Intent" in text
    assert recorded(tmp_path) is None
