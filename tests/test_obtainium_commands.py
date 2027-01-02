import io
import json
from urllib.parse import parse_qs, urlsplit

import pytest

# Loaded before any test patches reap.state.now, so the sent_at check fails if the step binds `now` on import,
# even when this file runs alone (in a whole-suite run, other test files load it first).
import reap.obtainium.step
from reap import cli
from reap.appdata import Apps
from reap.errors import DeviceError
from reap.obtainium.applist import DATA, list_script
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


@pytest.fixture(autouse=True)
def no_app_settings(monkeypatch):
    """What the settings step does with an app is tests/test_settings_step.py's: here no app has a mapping."""
    monkeypatch.setattr("reap.appdata.Apps.mapping", lambda self, app: None)


def web(tag="v7.19.0", apps=APPS):
    releases = [{"tag_name": "v1.6.17", "name": "v1.6.17", "published_at": "2026-09-13T00:00:00Z", "prerelease": False,
                 "draft": False, "assets": [{"name": "app-arm64-v8a-release.apk", "browser_download_url": OBT}]}]
    return FakeWeb({
        f"{PACK_API}/releases/latest": json.dumps({"tag_name": tag, "assets": [
            {"name": f"obtainium-emulation-pack-{tag}.json", "browser_download_url": "https://dl.example/pack.json"}]}),
        "https://dl.example/pack.json": json.dumps({"apps": apps, "settings": {}}),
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
    dev.links = []
    dev.tap = None  # what you do in the dialog a link opens; None: nothing, and no app list where reap looks

    def am_start(command):
        """Android as the script meets it: no argument over 131,071 bytes."""
        link = dev.pushed[SCRIPT].decode().split("-d '")[1].split("'")[0]
        if len(link) > 131_071:
            raise DeviceError(f"FAKE1: `{command}` failed: am: Argument list too long")
        dev.links.append(link)
        if dev.tap:
            dev.tap(dev, apps_in(link))
        return "Starting: Intent { act=android.intent.action.VIEW }\n"

    dev.on("sh ", am_start)
    return dev


def run(tmp_path, args, dev, w, config=CONFIG):
    (tmp_path / "config.yaml").write_text(config, encoding="utf-8")
    out = io.StringIO()
    code = cli.main(["--workspace", str(tmp_path), *args], adb=FakeAdb([dev]), out=out, http=w, ask=lambda q: True)
    return code, out.getvalue()


def apps_in(link):
    return json.loads(parse_qs(urlsplit(link).query)["url"][0])


def sent(dev):
    """The apps in the links Obtainium was started on, or None if it was started on none."""
    return [app for link in dev.links for app in apps_in(link)] if dev.links else None


FOLDER = f"{DATA}/{OBTAINIUM}/files/app_data"


def file_of(id):
    return f"{FOLDER}/{id}.json"


def write(dev, app, **settings):
    """An entry as Obtainium 1.7.4 keeps it: its own settings beside the pack's, one of them a credential."""
    kept = {"about": "", "github-creds": "SECRET", "trackOnly": False, **json.loads(app.get("additionalSettings", "{}")), **settings}
    dev.remote_files[file_of(app["id"])] = json.dumps({**app, "latestVersion": "1", "additionalSettings": json.dumps(kept), "lastUpdateCheck": None}).encode()


def checks_for_updates(dev):
    """Obtainium's update check writes every entry again, with the time; an import leaves none, since the pack has none."""
    for path in [path for path in dev.remote_files if path.startswith(FOLDER)]:
        dev.remote_files[path] = json.dumps({**json.loads(dev.remote_files[path]), "lastUpdateCheck": 1_790_000_000_000_000}).encode()


def taps(dev, apps):
    """Continue: Obtainium writes every entry of the link."""
    dev.remote_dirs.add(FOLDER)
    for app in apps:
        write(dev, app)


def misses(dev, apps):
    """The dialog is dismissed. Obtainium has started, so its list is there."""
    dev.remote_dirs.add(FOLDER)


def state_file(tmp_path):
    return tmp_path / "var" / "devices" / "THOR0001" / "state.json"


def recorded(tmp_path):
    return DeviceState.load(state_file(tmp_path)).data["obtainium_import"]


def reason(text):
    """The line under the import line of the printed plan, which says why the pack is sent."""
    lines = text.splitlines()
    (index,) = [i for i, line in enumerate(lines) if line.startswith(f"  {'import':<16} ")]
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
    # The send is the last thing reap starts on the device; afterwards it only reads Obtainium's app list.
    after = dev.commands[dev.commands.index(f"sh {SCRIPT}") + 1 :]
    assert after[0] == f"rm -f {SCRIPT}" and set(after[1:]) == {list_script(OBTAINIUM)}
    record = recorded(tmp_path)  # the fake device's second new install, after PPSSPP's
    assert (record["tag"], record["obtainium_first_install_time"]) == ("v7.19.0", "2026-10-12 11:00:02")
    assert record["sent_at"] == "2026-10-13T17:00:00+00:00"


def test_not_sent_again_while_nothing_changed_and_sent_on_a_new_tag(tmp_path):
    dev = device()
    run(tmp_path, ["apply", "--yes"], dev, web())
    dev.links.clear()
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert (code, sent(dev)) == (0, None), text
    code, text = run(tmp_path, ["apply", "--yes"], dev, web(tag="v7.20.0"))
    assert (code, sent(dev)) == (2, APPS)
    assert reason(text) == because("the pack tag changed from v7.19.0")
    assert recorded(tmp_path)["tag"] == "v7.20.0"


def test_reimport_sends_the_same_tag_again(tmp_path):
    dev = device()
    run(tmp_path, ["apply", "--yes"], dev, web())
    dev.links.clear()
    code, text = run(tmp_path, ["apply", "--yes", "--reimport"], dev, web())
    assert (code, sent(dev)) == (2, APPS)
    assert reason(text) == because("--reimport")


def test_obtainium_gone_since_the_last_send_is_installed_and_sent_the_pack_again(tmp_path):
    dev = device()
    run(tmp_path, ["apply", "--yes"], dev, web())
    del dev.packages[OBTAINIUM], dev.dumpsys[OBTAINIUM]  # uninstalled, or the device was reset; reap's record stays
    dev.links.clear()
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
    dev.links.clear()
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert (code, sent(dev)) == (2, APPS), text
    assert reason(text) == because("Obtainium was reinstalled (its firstInstallTime changed), so its app list is empty")
    assert recorded(tmp_path)["obtainium_first_install_time"] == "2026-10-14 09:00:00"


def test_without_a_first_install_time_in_dumpsys_the_record_still_settles(tmp_path):
    dev = device(**{OBTAINIUM: 3})
    dev.dumpsys[OBTAINIUM] = "    versionName=1.0\n"
    run(tmp_path, ["apply", "--yes"], dev, web(), config=NO_OBTAINIUM)
    assert recorded(tmp_path)["obtainium_first_install_time"] == ""
    dev.links.clear()
    code, text = run(tmp_path, ["apply", "--yes"], dev, web(), config=NO_OBTAINIUM)
    assert (code, sent(dev)) == (0, None), text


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


def longer(*sizes):
    """APPS, then an entry with a text of each size."""
    return [*APPS, *({"id": f"org.example.app{n}", "url": "https://example.org/", "name": f"App {n}", "about": "x" * size}
                     for n, size in enumerate(sizes))]


def test_a_pack_too_long_for_one_link_is_sent_in_parts_and_says_so(tmp_path):
    apps, dev = longer(90_000, 90_000), device()
    code, text = run(tmp_path, ["plan"], dev, web(apps=apps))
    assert code == 2, text
    assert "in 2 parts" in text
    code, text = run(tmp_path, ["apply", "--yes"], dev, web(apps=apps))
    assert (code, len(dev.links), sent(dev)) == (2, 2, apps), text
    assert "sent pack v7.19.0 to Obtainium in 2 parts. Tap Continue in its Import apps dialog 2 times" in text
    code, text = run(tmp_path, ["plan"], dev, web(apps=apps))
    assert code == 0, text
    code, text = run(tmp_path, ["by-hand"], dev, web(apps=apps))  # the taps, for whoever holds the device
    assert code == 0 and "check  tap Continue in its Import apps dialog 2 times" in text, text


def test_when_a_later_part_fails_nothing_is_recorded_so_every_part_is_sent_again(tmp_path):
    apps, dev = longer(90_000, 90_000), device(**{OBTAINIUM: 3})
    answers = iter(["Starting: Intent { ... }\n", "Error: Activity not started\n"])
    dev.on(f"sh {SCRIPT}", lambda c: next(answers))
    code, text = run(tmp_path, ["apply", "--yes"], dev, web(apps=apps), config=NO_OBTAINIUM)
    assert code == 1
    assert "FAIL  obtainium import, part 2 of 2: Error: Activity not started" in text
    assert recorded(tmp_path) is None


def test_a_pack_that_fits_no_link_is_a_problem_that_says_what_to_do_and_stops_nothing_else(tmp_path):
    apps, dev = longer(140_000), device(**{OBTAINIUM: 3})
    code, text = run(tmp_path, ["plan"], dev, web(apps=apps), config=NO_OBTAINIUM)
    assert code == 1
    (problem,) = [line for line in text.splitlines() if line.startswith("  problem")]
    assert "App 0" in problem and "Obtainium import" in problem and "obtainium.import: false" in problem
    code, text = run(tmp_path, ["by-hand"], dev, web(apps=apps), config=NO_OBTAINIUM)
    assert code == 1 and "  check  pack v7.19.0 can't be sent" in text  # the pack's own way in is yours to do
    code, text = run(tmp_path, ["apply", "--yes"], dev, web(apps=apps), config=NO_OBTAINIUM)
    assert (code, sent(dev), recorded(tmp_path)) == (1, None, None), text
    assert "org.ppsspp.ppsspp" in dev.packages


TOKEN = "obtainium: {github_token: 'command:no-such-program-here'}\n"  # a look-up would fail
WAITS = f"  {'note':<16} {reap.obtainium.step.TOKEN_WAITS}"


def test_a_token_in_the_config_is_one_note_that_looks_nothing_up_and_changes_nothing_else(tmp_path):
    def both(name, config):
        folder, dev = tmp_path / name, device()
        folder.mkdir()
        dev.tap = taps
        return [run(folder, args, dev, web(), config=config) for args in (["plan"], ["apply", "--yes"], ["plan"], ["by-hand"])], sent(dev)

    (without, links), (with_one, same) = both("without", CONFIG), both("with", CONFIG + TOKEN)
    assert [code for code, _text in with_one] == [code for code, _text in without] and links == same == APPS
    for (_code, text), (_code, plain), notes in zip(with_one, without, (1, 1, 1, 0)):  # apply prints its plan first; by-hand lists only what is yours
        lines = text.splitlines()
        assert lines.count(WAITS) == notes and [line for line in lines if line != WAITS] == plain.splitlines()
    assert recorded(tmp_path / "with")["tag"] == "v7.19.0" and "no-such-program-here" not in state_file(tmp_path / "with").read_text(encoding="utf-8")


def test_the_tokens_note_goes_by_obtainium_and_not_by_the_packs_switch(tmp_path):
    for config, notes in (
        (CONFIG + TOKEN.replace("{", "{import: false, "), 1), (CONFIG + "obtainium: {github_token: none}\n", 0), (NO_OBTAINIUM + TOKEN, 0),
    ):
        _code, text = run(tmp_path, ["plan"], device(), web(), config=config)
        assert text.splitlines().count(WAITS) == notes, text


def imported(tmp_path, apps=APPS, tap=taps):
    """A device that was sent the pack, and what you did with the dialog. Later links are missed until a test says otherwise."""
    dev = device()
    dev.tap = tap
    code, text = run(tmp_path, ["apply", "--yes"], dev, web(apps=apps))
    dev.links.clear()
    dev.tap = misses
    return dev, code, text


def nothing_to_import(tmp_path, dev, w):
    code, text = run(tmp_path, ["plan"], dev, w)
    assert (code, "nothing to do" in text, "import" in text) == (0, True, False), text
    code, text = run(tmp_path, ["by-hand"], dev, w)
    assert code == 0 and "nothing for you to do" in text, text


def changed(app, **settings):
    return {**app, "additionalSettings": json.dumps({**json.loads(app.get("additionalSettings", "{}")), **settings})}


def test_a_tap_that_took_is_seen_at_once_and_nothing_is_left_to_do(tmp_path):
    dev, code, text = imported(tmp_path)
    assert code == 0 and "Obtainium has pack v7.19.0's 3 apps\n" in text, text
    nothing_to_import(tmp_path, dev, web())
    assert "SECRET" not in text + state_file(tmp_path).read_text()


def test_a_missed_tap_stays_in_plan_until_you_tap(tmp_path):
    dev, code, text = imported(tmp_path, tap=misses)
    assert code == 2 and "it isn't in its app list yet" in text, text
    for _time in range(2):
        code, text = run(tmp_path, ["plan"], dev, web())
        assert code == 2 and "but it isn't in Obtainium's app list" in reason(text), text
        assert "obtainium.import: false" in reason(text)
    code, text = run(tmp_path, ["by-hand"], dev, web())
    assert "  to do  tap Continue in its Import apps dialog (pack v7.19.0" in text, text
    dev.tap = taps
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())  # no --reimport
    assert (code, sent(dev)) == (0, APPS), text
    nothing_to_import(tmp_path, dev, web())


def test_a_tap_after_apply_gave_up_waiting_counts(tmp_path):
    dev, _code, _text = imported(tmp_path, tap=misses)
    taps(dev, APPS)
    nothing_to_import(tmp_path, dev, web())
    del dev.remote_files[file_of("904332840")]  # and what you remove after it is yours, though no apply saw it arrive
    nothing_to_import(tmp_path, dev, web())


def test_apply_waits_for_the_last_entries_to_be_written(tmp_path, monkeypatch):
    dev = device()
    dev.tap = lambda dev, apps: taps(dev, apps[:2])
    waits = []

    def sleep(seconds):
        waits.append(seconds)
        if len(waits) == 2:
            write(dev, APPS[2])

    monkeypatch.setattr("reap.obtainium.step.sleep", sleep)
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert code == 0 and "3 apps\n" in text and len(waits) == 2, text


@pytest.mark.parametrize("yours", [
    lambda dev: dev.remote_files.pop(file_of("904332840")),
    lambda dev: write(dev, {**APPS[0], "url": "https://mine.example/"}, sortMethodChoice="none"),
], ids=["removed", "edited"])
def test_what_you_change_in_obtainium_brings_no_import_back(tmp_path, yours):
    dev, _code, _text = imported(tmp_path)
    yours(dev)
    others = {path: data for path, data in dev.remote_files.items() if path.startswith(FOLDER) and path != file_of("487343354")}
    nothing_to_import(tmp_path, dev, web())
    # Nor does a new release, which imports only what it adds or changes: here the entry it changes isn't yours.
    new = [APPS[0], changed(APPS[1], versionExtractionRegEx="v(.*)"), APPS[2]]
    code, text = run(tmp_path, ["plan"], dev, web("v7.20.0", new))
    assert code == 2 and "1 of pack v7.20.0's 3 apps" in text and "RetroArch (AArch64)" in text, text
    dev.tap = taps
    code, text = run(tmp_path, ["apply", "--yes"], dev, web("v7.20.0", new))
    assert (code, sent(dev)) == (0, [new[1]]) and "the 1 app sent from pack v7.20.0" in text, text
    assert {path: data for path, data in dev.remote_files.items() if path.startswith(FOLDER) and path != file_of("487343354")} == others
    nothing_to_import(tmp_path, dev, web("v7.20.0", new))


def test_a_missed_tap_on_a_release_that_only_changes_entries_is_seen(tmp_path):
    dev, _code, _text = imported(tmp_path)
    new = [changed(APPS[0], sortMethodChoice="none"), *APPS[1:]]
    code, text = run(tmp_path, ["apply", "--yes"], dev, web("v7.20.0", new))
    assert (code, sent(dev)) == (2, [new[0]]), text
    code, text = run(tmp_path, ["plan"], dev, web("v7.20.0", new))
    assert code == 2 and "but it isn't in Obtainium's app list" in reason(text), text


def test_a_release_that_changes_nothing_for_obtainium_has_no_import(tmp_path):
    dev, _code, _text = imported(tmp_path)
    nothing_to_import(tmp_path, dev, web("v7.20.0"))


def test_only_the_part_that_didnt_arrive_is_sent_again(tmp_path):
    apps = longer(90_000, 90_000)
    dev, code, text = imported(tmp_path, apps, lambda dev, part: (taps if part[0] == APPS[0] else misses)(dev, part))
    assert code == 2 and "in 2 parts, but part 2 isn't in its app list yet" in text, text
    code, text = run(tmp_path, ["plan"], dev, web(apps=apps))
    assert code == 2 and "in 2 parts, but part 2 didn't arrive" in reason(text) and "1 of pack v7.19.0's 5 apps" in text, text
    dev.tap = taps
    code, text = run(tmp_path, ["apply", "--yes"], dev, web(apps=apps))
    assert (code, sent(dev)) == (0, apps[-1:]), text
    nothing_to_import(tmp_path, dev, web(apps=apps))


def test_one_app_added_by_hand_after_a_missed_tap_isnt_the_import(tmp_path):
    dev, _code, _text = imported(tmp_path, tap=misses)
    write(dev, APPS[0])
    code, text = run(tmp_path, ["plan"], dev, web())
    assert code == 2 and "2 of pack v7.19.0's 3 apps" in text, text


def test_what_obtainium_itself_changes_as_it_imports_is_no_difference(tmp_path):
    apps = [changed(APPS[0], versionDetection=True), *APPS[1:]]
    dev, code, text = imported(tmp_path, apps, lambda dev, part: (taps(dev, part), write(dev, part[0], versionDetection=False)))
    assert code == 0 and "3 apps\n" in text, text
    state_file(tmp_path).unlink()  # by the list alone, as from another computer
    nothing_to_import(tmp_path, dev, web(apps=apps))


def test_an_entry_obtainium_keeps_otherwise_than_the_pack_is_named_once(tmp_path):
    dev, code, text = imported(tmp_path, tap=lambda dev, part: (taps(dev, part), write(dev, part[0], sortMethodChoice="other")))
    assert code == 0 and "3 apps, but not as the pack has them: PPSSPP\n" in text, text
    nothing_to_import(tmp_path, dev, web())


def test_an_app_installed_from_its_placeholder_id_is_still_there(tmp_path):
    dev, _code, _text = imported(tmp_path)
    entry = json.loads(dev.remote_files.pop(file_of("487343354")))
    dev.remote_files[file_of("com.retroarch.aarch64")] = json.dumps({**entry, "id": "com.retroarch.aarch64"}).encode()
    state_file(tmp_path).unlink()  # by the list alone, as from another computer
    nothing_to_import(tmp_path, dev, web())


def test_clearing_obtainiums_data_lists_the_whole_import_again(tmp_path):
    dev, _code, _text = imported(tmp_path)
    for app in APPS:
        del dev.remote_files[file_of(app["id"])]
    code, text = run(tmp_path, ["plan"], dev, web())
    assert code == 2 and reason(text) == because("Obtainium's app list is empty now"), text


def test_a_missed_reimport_of_an_app_you_removed_stays_listed(tmp_path):
    dev, _code, _text = imported(tmp_path)
    del dev.remote_files[file_of("904332840")]
    code, text = run(tmp_path, ["apply", "--yes", "--reimport"], dev, web())
    assert (code, sent(dev)) == (2, APPS), text
    code, text = run(tmp_path, ["plan"], dev, web())
    assert code == 2 and "1 of pack v7.19.0's 3 apps" in text and "Obtainium Emulation Pack" in text, text


def test_a_reimport_onto_a_full_list_says_reap_cant_check_and_doesnt_wait(tmp_path, monkeypatch):
    dev, _code, _text = imported(tmp_path)
    monkeypatch.setattr("reap.obtainium.step.sleep", lambda seconds: pytest.fail("nothing to wait for"))
    code, text = run(tmp_path, ["apply", "--yes", "--reimport"], dev, web())
    assert code == 2 and "reap can't check that you did: its app list already had all of it" in text, text
    nothing_to_import(tmp_path, dev, web())


@pytest.mark.parametrize("answer, why", [
    (lambda c: "refused\n", "adb isn't allowed to read it"),
    (lambda c: "list\nunreadable\n", "a file in it isn't an entry as reap knows them"),
    (lambda c: "list\n[]\n", "a file in it isn't an entry as reap knows them"),
], ids=["refused", "unreadable-file", "another-shape"])
def test_a_list_reap_cant_read_is_said_and_the_record_decides(tmp_path, monkeypatch, answer, why):
    monkeypatch.setattr("reap.obtainium.step.sleep", lambda seconds: pytest.fail("nothing to wait for"))
    dev = device()
    dev.on("if cd ", answer)
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert (code, sent(dev)) == (2, APPS) and f"reap can't check that you did: {why}" in text, text
    code, text = run(tmp_path, ["plan"], dev, web())
    assert code == 0 and "nothing to do" in text and f"reap can't see whether it arrived: {why}" in text, text
    code, text = run(tmp_path, ["by-hand"], dev, web())
    assert "  check  tap Continue" in text, text
    code, text = run(tmp_path, ["plan"], dev, web("v7.20.0"))
    assert code == 2 and reason(text) == because("the pack tag changed from v7.19.0") and "import           pack v7.20.0 into" in text


def test_a_refused_command_is_no_list_and_a_lost_device_is_an_error_without_the_files(tmp_path):
    dev, _code, _text = imported(tmp_path)

    def fails(command):
        raise DeviceError("FAKE1: failed: SECRET")

    dev.on("if cd ", fails)
    code, text = run(tmp_path, ["plan"], dev, web())
    assert code == 0 and "the device refused the command" in text and "SECRET" not in text, text

    def gone(command):
        raise DeviceError("FAKE1: device offline")

    dev.on("true", gone)
    code, text = run(tmp_path, ["plan"], dev, web())
    assert code == 1 and "device offline" in text and "SECRET" not in text, text


def test_a_token_you_gave_obtainium_is_no_difference(tmp_path):
    apps = [changed(APPS[0], **{"github-creds": ""}), *APPS[1:]]
    dev, _code, _text = imported(tmp_path, apps)  # Obtainium keeps the pack's empty one
    write(dev, apps[0], **{"github-creds": "SECRET"})
    state_file(tmp_path).unlink()  # by the list alone, as from another computer
    nothing_to_import(tmp_path, dev, web(apps=apps))


def test_an_app_that_was_there_before_reap_sent_anything_is_yours_to_remove(tmp_path):
    dev = device(**{OBTAINIUM: 3})
    dev.dumpsys[OBTAINIUM] = "    versionName=1.0\n    firstInstallTime=2026-10-14 09:00:00\n"
    taps(dev, APPS[:1])
    dev.tap = taps
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert (code, sent(dev)) == (0, APPS[1:]), text
    del dev.remote_files[file_of("org.ppsspp.ppsspp")]
    nothing_to_import(tmp_path, dev, web())


TURNED_OFF = Apps().stored("obtainium").facts.places["app_data"].turns_off


def turns_off(dev, apps, version="1.7.6"):
    """Continue, and Obtainium can't compare the version of the first app: it turns the setting off, and since 1.7.6 what goes with it."""
    taps(dev, apps)
    write(dev, apps[0], **{TURNED_OFF.setting: False}, **(TURNED_OFF.with_ if version == "1.7.6" else {}))


def resorts(dev, apps):
    """Continue, and Obtainium keeps a setting of the first app otherwise than the pack has it, which no scan says it does."""
    taps(dev, apps)
    write(dev, apps[0], sortMethodChoice="other")


def forgets(tmp_path, record):
    """reap's record of the import is gone, or is one from before reap read the list back."""
    state = DeviceState.load(state_file(tmp_path))
    old = {key: state.data["obtainium_import"][key] for key in ("tag", "obtainium_first_install_time", "sent_at")}
    state.data["obtainium_import"] = old if record == "old" else None
    state.save()


BY_CODE = [changed(APPS[0], **{TURNED_OFF.setting: True}, **{name: True for name, value in TURNED_OFF.with_.items() if value is False}), *APPS[1:]]


@pytest.mark.parametrize("record", ["none", "old"])
@pytest.mark.parametrize("version", ["1.7.4", "1.7.6"])
def test_what_obtainium_turns_off_itself_brings_no_import_back(tmp_path, record, version):
    dev, code, text = imported(tmp_path, BY_CODE, lambda dev, part: turns_off(dev, part, version))
    assert code == 0 and "3 apps\n" in text, text
    checks_for_updates(dev)
    forgets(tmp_path, record)
    nothing_to_import(tmp_path, dev, web(apps=BY_CODE))


@pytest.mark.parametrize("record", ["none", "old"])
def test_an_import_that_changes_nothing_reap_compares_is_listed_once_more_and_no_more(tmp_path, record):
    dev, _code, _text = imported(tmp_path, tap=resorts)
    checks_for_updates(dev)
    forgets(tmp_path, record)
    code, text = run(tmp_path, ["plan"], dev, web())
    assert code == 2 and "1 of pack v7.19.0's 3 apps" in text and "PPSSPP" in text, text
    dev.tap = resorts
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert (code, sent(dev)) == (0, APPS[:1]) and "but not as the pack has them: PPSSPP" in text, text
    nothing_to_import(tmp_path, dev, web())
    checks_for_updates(dev)
    nothing_to_import(tmp_path, dev, web())


@pytest.mark.parametrize("record", ["none", "old"])
@pytest.mark.parametrize("checked", [True, False], ids=["checked", "never-checked"])
def test_a_missed_tap_for_such_an_import_stays_listed(tmp_path, record, checked):
    dev, _code, _text = imported(tmp_path, tap=resorts)
    if checked:
        checks_for_updates(dev)
    forgets(tmp_path, record)
    for _time in range(2):
        code, text = run(tmp_path, ["apply", "--yes"], dev, web())
        assert code == 2 and "it isn't in its app list yet" in text, text
        checks_for_updates(dev)  # which isn't an import
        code, text = run(tmp_path, ["plan"], dev, web())
        assert code == 2 and "but it isn't in Obtainium's app list" in reason(text), text


def test_a_release_that_turns_on_what_obtainium_turned_off_is_listed_until_it_lands(tmp_path):
    old = [changed(APPS[0], **{TURNED_OFF.setting: True}), *APPS[1:]]
    dev, _code, _text = imported(tmp_path, old, turns_off)
    checks_for_updates(dev)
    new = web("v7.20.0", BY_CODE)
    for _time in range(2):  # the second after a missed tap
        code, text = run(tmp_path, ["plan"], dev, new)
        assert code == 2 and "1 of pack v7.20.0's 3 apps" in text, text
        code, text = run(tmp_path, ["apply", "--yes"], dev, new)
        assert code == 2 and "it isn't in its app list yet" in text, text
    dev.tap = turns_off  # and Obtainium still can't compare it
    code, text = run(tmp_path, ["apply", "--yes"], dev, new)
    assert code == 0 and "the 1 app sent from pack v7.20.0" in text, text
    checks_for_updates(dev)
    nothing_to_import(tmp_path, dev, new)


def test_an_entry_from_an_older_pack_isnt_one_obtainium_turned_off(tmp_path):
    dev, _code, _text = imported(tmp_path, [changed(BY_CODE[0], **TURNED_OFF.with_), *APPS[1:]])  # its setting is on
    forgets(tmp_path, "none")
    code, text = run(tmp_path, ["plan"], dev, web("v7.20.0", BY_CODE))
    assert code == 2 and "1 of pack v7.20.0's 3 apps" in text, text
