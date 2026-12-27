"""`library:` through the commands: `plan`, `apply`, `by-hand` and `doctor` on a device whose games go on its card, with ES-DE from
extra-apks/, against the stand-in tool."""

import json

import pytest

from reap import cli
from reap.errors import DeviceError
from reap.library.tool import Ended
from tests.apkbuild import make_apk
from tests.fakelibrary import CARD, GB, INTERNAL, FakeLibrary, Watched, artwork, files, games, refusal, report
from tests.fakes import FakeAdb, FakeDevice, InstallingDevice, device_props, with_card
from tests.test_doctor import run_doctor
from tests.test_plan_apply_commands import run, web
from tests.test_settings_formats import ES

ESDE, PSP = "org.es_de.frontend", "sony_playstation_portable"
CONFIG = f"""
systems: {{sony_playstation_portable: {{enabled: true}}}}
apps: {{obtainium: {{install: false}}, esde: {{install: true}}}}
obtainium: {{import: false}}
settings: {{folders: {{roms: {CARD}/ROMs, system_files: {CARD}/BIOS}}}}
"""


@pytest.fixture
def ws(tmp_path):
    """A workspace whose config names the stand-in tool, with something of each kind to copy."""
    tool = FakeLibrary(tmp_path)
    tool.answers(report(files(PSP, 8), games(PSP, "psp", 3 * GB), artwork("psp", PSP, GB)))
    (tmp_path / "extra-apks").mkdir()
    (tmp_path / "extra-apks" / "ES-DE.apk").write_bytes(make_apk(ESDE, 1, target_sdk=34))
    (tmp_path / "config.yaml").write_text(f"{CONFIG}library: {{command: {tool.command!r}}}\n", encoding="utf-8")
    tool.root = tmp_path
    return tool


def device():
    return InstallingDevice("FAKE1", device_props())


def library_lines(text):
    return [text_line for text_line in text.splitlines() if text_line.startswith("  library ")]


def test_plan_lists_the_copies_around_the_settings(ws):
    code, text = run(ws.root, ["plan"], device(), web())
    assert code == 2
    system_files, roms, media = library_lines(text)
    assert system_files.split()[1:3] == ["system", "files"] and f"-> {CARD}/BIOS" in system_files
    assert f"-> {CARD}/ROMs" in roms and f"-> {INTERNAL}/ES-DE/downloaded_media" in media  # ES-DE was never opened
    assert "library: `apply` copies the games and artwork last; what is yours to do can be done meanwhile" in text
    lines = text.splitlines()
    [pick] = [at for at, each in enumerate(lines) if "pick" in each and "esde's roms folder" in each]
    assert lines.index(system_files) < pick < lines.index(roms)
    assert [call["serial"] for call in ws.calls] == ["FAKE1", "FAKE1"]


def unopened(ws):
    """A device with a card and an ES-DE that has never been opened, `library.artwork: card` in the config."""
    config = ws.root / "config.yaml"
    config.write_text(config.read_text(encoding="utf-8").replace("library: {", "library: {artwork: card, "), encoding="utf-8")
    dev = with_card(device())
    asks = (("android.permission.MANAGE_EXTERNAL_STORAGE", None),)
    (ws.root / "extra-apks" / "ES-DE.apk").write_bytes(make_apk(ESDE, 1, target_sdk=34, permissions=asks))
    run(ws.root, ["apply", "--yes", "--no-library"], dev, web())  # installs ES-DE; it has never been opened
    return dev


def test_library_artwork_on_a_new_device_takes_the_apply_after_es_de_was_opened(ws):
    dev = unopened(ws)
    _, text = run(ws.root, ["apply", "--yes"], dev, web())
    assert "library: artwork isn't copied: library.artwork puts it on the card, and esde makes es_settings.xml" in text
    assert ws.copied == ["bios", "roms"]  # the games don't wait for it
    dev.remote_files[f"{INTERNAL}/ES-DE/settings/es_settings.xml"] = ES
    _, text = run(ws.root, ["apply", "--yes"], dev, web())
    assert ws.copied == ["bios", "roms", "media"] and "ok    library: artwork for 1 system copied" in text
    assert f"-> {CARD}/ES-DE/downloaded_media" in library_lines(text)[0]
    assert f'"MediaDirectory" value="{CARD}/ES-DE/downloaded_media"'.encode() in dev.remote_files[f"{INTERNAL}/ES-DE/settings/es_settings.xml"]
    assert [call["argv"][-2:] for call in ws.calls if "media" in call["argv"]] == [["--esde-dir", "sd"]] * 3
    _, text = run(ws.root, ["plan"], dev, web())
    assert library_lines(text) == [] and "MediaDirectory" not in text


def test_es_de_is_closed_before_the_import_shows_its_dialog(ws):
    dev = unopened(ws)
    dev.remote_files[f"{INTERNAL}/ES-DE/settings/es_settings.xml"] = ES
    run(ws.root, ["apply", "--yes", "--no-library"], dev, web())
    config = ws.root / "config.yaml"
    config.write_text(config.read_text(encoding="utf-8").replace("obtainium: {install: false}, ", "").replace("{import: false}", "{import: true}"),
                      encoding="utf-8")
    for command in ("sh ", "rm -f "):  # what the import sends to the device
        dev.on(f"{command}/data/local/tmp/reap/", lambda command: "")
    before = len(dev.commands)
    _, text = run(ws.root, ["apply", "--yes"], dev, web())
    did = dev.commands[before:]
    sent = next(at for at, command in enumerate(did) if command.startswith("sh /data/local/tmp/reap/"))
    assert f"am force-stop {ESDE}" in did[:sent] and not any(command.startswith(("am force-stop", "input keyevent")) for command in did[sent:])
    assert "media" in ws.copied


def test_artwork_isnt_copied_where_es_de_wasnt_told_to_look(ws):
    dev = unopened(ws)
    dev.remote_files[f"{INTERNAL}/ES-DE/settings/es_settings.xml"] = ES

    def refused(command):
        raise DeviceError("cp: Permission denied")
    dev.on("cp ", refused)
    code, text = run(ws.root, ["apply", "--yes"], dev, web())
    assert code == 1 and "media" not in ws.copied
    assert (f"  FAIL  library: artwork for 1 system (1.0 GB) to {CARD}/ES-DE/downloaded_media not copied: esde doesn't look there yet, since"
            " its es_settings.xml doesn't say so") in text
    assert "  FAIL  esde: es_settings.xml: cp: Permission denied" in text


def test_your_tool_and_a_folder_written_with_card_agree_by_its_path(ws):
    config = ws.root / "config.yaml"
    config.write_text(config.read_text(encoding="utf-8").replace(f"{CARD}/", "card:"), encoding="utf-8")
    dev = with_card(device())
    _, text = run(ws.root, ["plan"], dev, web())
    system_files, roms, _media = library_lines(text)
    assert "until they agree" not in text and f"-> {CARD}/BIOS " in system_files and f"-> {CARD}/ROMs " in roms
    config.write_text(config.read_text(encoding="utf-8").replace("card:ROMs", "card:Games"), encoding="utf-8")
    _, text = run(ws.root, ["plan"], dev, web())
    assert (f"library: your copy tool puts games in {CARD}/ROMs and settings.folders.roms is {CARD}/Games (card:Games): set"
            " settings.folders.roms to card:ROMs.") in text
    ws.answers(report(games(PSP, "PSP2", 3 * GB, root=f"{CARD}/Games")))
    _, text = run(ws.root, ["plan"], dev, web())
    assert f"puts games in {CARD}/Games/PSP2, and reap's folder for them is {CARD}/Games/psp (card:Games). No games" in text


def applied(text):
    """What `apply` printed after its plan."""
    return text.split("\nTHOR0001:\n")[1].splitlines()


def test_apply_copies_last_with_everything_else_on_screen(ws):
    code, text = run(ws.root, ["apply", "--yes"], device(), web())
    lines = applied(text)
    first = lines.index("  the system files copy starts now: 8 B. Ctrl-C stops it; the next apply goes on from there")
    assert lines[first + 1].startswith("  ok    library: system files for 1 system copied in ")
    starts = lines.index("  the games copy starts now: 3.0 GB. What is listed above is yours to do meanwhile. Ctrl-C stops it; the next apply"
                         " goes on from there")
    assert any("esde's roms folder" in each for each in lines[first + 2 : starts])
    assert [each.rsplit(" in ", 1)[0] for each in lines[starts + 1 :]] == [
        "  the artwork copy starts now: 1.0 GB. Ctrl-C stops it; the next apply goes on from there",
        "  ok    library: games for 1 system copied", "  ok    library: artwork for 1 system copied",
        "  `reap by-hand` lists what is yours to do, at any time"]
    assert code == 2 and ws.copied == ["bios", "roms", "media"]  # the picks are yours
    _, text = run(ws.root, ["plan"], device(), web())
    assert library_lines(text) == []


def test_the_copying_run_leaves_state_json_to_a_second_one(ws):
    state = ws.root / "var" / "devices" / "THOR0001" / "state.json"
    ws.copies(writes={str(state): '{"from": "the second run"}'})
    run(ws.root, ["apply", "--yes"], device(), web())
    assert ws.copied and json.loads(state.read_text()) == {"from": "the second run"}


def test_ctrl_c_ends_the_run_with_the_next_device_untouched(ws):
    ws.answers(report(files(PSP, 8, 0), games(PSP, "psp", 3 * GB), artwork("psp", PSP, GB)))
    ws.copies(systems=0, ctrl_c=True)
    second = InstallingDevice("FAKE2", device_props(**{"ro.serialno": "THOR0002"}))
    code, text = run(ws.root, ["apply", "--all", "--yes"], [device(), second], web())
    assert code == 1 and ws.copied == ["roms"]
    assert "  FAIL  library: you stopped the games copy with 3.0 GB left for 1 system: the next apply goes on from there" in text
    assert text.splitlines()[-1] == "stopped, so nothing was done on THOR0002"
    assert ESDE not in second.packages


def test_ctrl_c_as_the_copy_ends_still_ends_the_run(ws):
    ws.copies(ctrl_c=True, exit=0)
    config = ws.root / "config.yaml"
    config.write_text(config.read_text().replace("library: {", "library: {copy: [games], ")
                      + "profiles: [{name: other, match: {serial: THOR0002}, library: {copy: []}}]\n", encoding="utf-8")
    second = InstallingDevice("FAKE2", device_props(**{"ro.serialno": "THOR0002"}))
    code, text = run(ws.root, ["apply", "--all", "--yes"], [device(), second], web())
    assert "  ok    library: games for 1 system copied in" in text and "  FAIL" not in text and "problem" not in text
    assert code == 1 and text.splitlines()[-1] == "stopped, so nothing was done on THOR0002"  # the device not reached is the failure


def test_each_steps_outcomes_are_out_before_the_tool_speaks(ws, monkeypatch):
    out = Watched()
    monkeypatch.setattr("reap.library.step.copy", lambda *given: out.seen() or Ended(0, False, 1))
    cli.main(["--workspace", str(ws.root), "apply", "--yes"], adb=FakeAdb([device()]), out=out, http=web())
    assert "esde's roms folder" in out.at_once.split("\nTHOR0001:\n")[1]


def test_by_hand_leaves_the_copies_to_apply(ws):
    code, text = run(ws.root, ["by-hand"], device(), web())
    assert code == 0 and "\nlibrary\n" not in text
    assert "`reap apply` still has changes of its own to make" in text


@pytest.mark.parametrize("command", [["plan"], ["apply", "--yes"], ["by-hand"]])
def test_no_library_leaves_it_out(ws, command):
    code, text = run(ws.root, [*command, "--no-library"], device(), web())
    assert ws.calls == [] and "librar" not in text.lower()


def test_an_unreachable_library_doesnt_fail_the_plan_and_a_refusal_does(ws):
    ws.answers(refusal("nas is away", "unreachable"), exit=1)
    away_code, away = run(ws.root, ["plan", "--no-library"], device(), web())
    code, text = run(ws.root, ["plan"], device(), web())
    assert code == away_code == 2 and "couldn't reach your library or the device (nas is away): not checked" in text
    ws.answers(refusal("two removable volumes"), exit=1)
    code, text = run(ws.root, ["plan"], device(), web())
    assert code == 1 and f"  {'problem':<16} library: your copy tool refuses: two removable volumes" in text
    assert "esde's roms folder" in text  # the other steps carry on


def test_a_library_nobody_checked_is_never_nothing_to_do(ws):
    (ws.root / "config.yaml").write_text(
        f"apps: {{obtainium: {{install: false}}}}\nobtainium: {{import: false}}\nsystem_set: none\n"
        f"systems: {{nintendo_wiiu: {{enabled: true, emulator: obtainium}}}}\nlibrary: {{command: {ws.command!r}, copy: [games]}}\n",
        encoding="utf-8")
    (ws.root / "extra-apks" / "ES-DE.apk").unlink()
    dev = device()
    dev.packages["dev.imranr.obtainium"] = 3  # nothing for reap to install or grant
    dev.ops[("dev.imranr.obtainium", "REQUEST_INSTALL_PACKAGES")] = "allow"
    ws.answers(refusal("nas is away", "unreachable"), exit=1)
    _, text = run(ws.root, ["plan"], dev, web())
    assert "nothing else to do" in text and "  nothing to do" not in text
    _, text = run(ws.root, ["by-hand"], dev, web())
    assert "1 thing for you to do" in text and "  check  run `reap apply` again once reap can see your library" in text


def test_doctor_says_whether_each_command_starts(tmp_path):
    tool = FakeLibrary(tmp_path)
    (tmp_path / "config.yaml").write_text(
        f"library: {{command: {tool.command!r}}}\nprofiles:\n"
        "  - {name: other, match: {serial: X1}, library: {command: no-such-tool-anywhere}}\n"
        f"  - {{name: same, match: {{serial: X2}}, library: {{command: {tool.command!r}}}}}\n", encoding="utf-8")
    code, text = run_doctor(tmp_path, FakeAdb([FakeDevice()]))
    said = [each for each in text.splitlines() if "library:" in each]
    assert len(said) == 2 and said[0] == f"ok    library: {tool.command}: starts"
    assert said[1].startswith("FAIL  library: no-such-tool-anywhere: your copy tool can't be started") and code == 1
    assert [call["argv"] for call in tool.calls] == [["--help"]]
