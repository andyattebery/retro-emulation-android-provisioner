"""`library:` through the commands: `plan`, `apply`, `by-hand` and `doctor` on a device whose games go on its card, with ES-DE from
extra-apks/, against the stand-in tool."""

import pytest

from tests.apkbuild import make_apk
from tests.fakelibrary import CARD, GB, INTERNAL, FakeLibrary, artwork, files, games, refusal, report
from tests.fakes import FakeAdb, FakeDevice, InstallingDevice, device_props
from tests.test_doctor import run_doctor
from tests.test_plan_apply_commands import run, web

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
    assert text.count("reap doesn't copy yet") == 1
    lines = text.splitlines()
    [pick] = [at for at, each in enumerate(lines) if "pick" in each and "esde's roms folder" in each]
    assert lines.index(system_files) < pick < lines.index(roms)
    assert [call["serial"] for call in ws.calls] == ["FAKE1", "FAKE1"]


def test_apply_says_plainly_that_it_copies_nothing(ws):
    code, text = run(ws.root, ["apply", "--yes"], device(), web())
    assert code == 2
    outcomes = [each for each in text.splitlines() if "library:" in each and each.startswith("  ok")]
    assert len(outcomes) == 3 and all("not copied: reap doesn't copy yet; run your copy tool" in each for each in outcomes)
    assert all({"--rsync-dry-run", "--json"} <= set(call["argv"]) for call in ws.calls)


def test_by_hand_lists_the_copies(ws):
    code, text = run(ws.root, ["by-hand"], device(), web())
    assert code == 0
    under = text.split("\nlibrary\n")[1].split("\n\n")[0].splitlines()
    assert len(under) == 3 and all(each.startswith("  to do  copy the ") for each in under)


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
    assert "1 thing for you to do" in text and "  check  copy what is left of your library, which reap couldn't see" in text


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
