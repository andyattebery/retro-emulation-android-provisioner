"""Your library's system files through the commands (docs/topics/library.md#the-system-files): the stand-in tool copies them to a
simulated handheld with a card, and RetroArch gets its BIOS files from there in the same run."""

import json
import zlib

import pytest

import reap.library.step as library_step
from reap.buildbot.index import BUILDBOT
from reap.cores import sideload
from tests.apkbuild import make_zip
from tests.fakelibrary import CARD, GB, INTERNAL, FakeLibrary, files, games, refusal, report
from tests.fakenet import Page
from tests.fakeretroarch import retroarch_device
from tests.test_cores_commands import run as run_reap, web as retroarch_web

KIB = 1 << 10
SO = b"\x7fELF core"
CFG = f"{INTERNAL}/Android/data/com.retroarch.aarch64/files/retroarch.cfg"
SYSTEM = f"{INTERNAL}/RetroArch/system"
BIOS = f"{CARD}/BIOS"
CD = {"bios_CD_U.bin": 128 * KIB, "bios_CD_E.bin": 128 * KIB}
SATURN = {"sega_101.bin": 512 * KIB}
LATER = "(once copied from your library)"
CORES = {"genesis_plus_gx": "sega_cd", "yabasanshiro": "sega_saturn"}


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(sideload, "sleep", lambda seconds: None)


def bios(system, names, send=None):
    """One system's files in the report, each with its size, all still to send unless `send` says how many bytes are."""
    return {**files(system, sum(names.values()), send), "names": names}


@pytest.fixture
def handheld(tmp_path, monkeypatch):
    """`run` a command on a handheld with RetroArch on it and nothing in its system-files folder. What the stand-in says it copied is
    then on the handheld."""
    tool, dev = FakeLibrary(tmp_path), retroarch_device()
    dev.remote_files[CFG] = f'system_directory = "{SYSTEM}"\n'.encode()
    copy = library_step.copy

    def in_report():
        return json.loads((tool.folder / "answer.json").read_text())["stdout"].get("transfers")

    def copy_to_device(*args):
        whole = in_report()
        ended, now = copy(*args), in_report()
        for each in whole if now is None else [each for each in now if not each["send"]["files"]]:  # None: the test took the report away
            if each["kind"] == "bios":
                dev.remote_files.update({f"{each['to']}/{name}": bytes(size) for name, size in each["names"].items()})
        return ended

    monkeypatch.setattr(library_step, "copy", copy_to_device)
    pages = retroarch_web()
    crc = f"{zlib.crc32(SO) & 0xFFFFFFFF:08x}"
    pages.pages[f"{BUILDBOT}/arm64-v8a/.index-extended"] = Page("".join(
        f"2026-10-12 {crc} {core}_libretro_android.so.zip\n" for core in CORES).encode())
    for core in CORES:
        pages.pages[f"{BUILDBOT}/arm64-v8a/{core}_libretro_android.so.zip"] = Page(make_zip({f"{core}_libretro_android.so": SO}))

    def run(*args, kinds="[system_files]", folder=BIOS):
        systems = ", ".join(f"{system}: {{enabled: true, core: {core}}}" for core, system in CORES.items())
        config = (f"apps: {{obtainium: {{install: false}}}}\nobtainium: {{import: false}}\nsystems: {{{systems}}}\n"
                  f"settings: {{folders: {{roms: {CARD}/ROMs, system_files: {folder}}}}}\nlibrary: {{command: {tool.command!r}, copy: {kinds}}}\n")
        return run_reap(tmp_path, list(args), dev, pages, config)

    tool.run, tool.dev = run, dev
    tool.answers(report(bios("sega_cd", CD), bios("sega_saturn", SATURN)))
    return tool


def of(text, *starts):
    """The lines that start with any of these, their columns run together."""
    lines = [" ".join(line.split()) for line in text.splitlines()]
    return [line for line in lines if line.startswith(starts)]


def test_a_new_handheld_gets_its_system_files_and_the_app_gets_them_in_one_run(handheld):
    code, plan = handheld.run("plan")
    copies = [f"copy retroarch {n} {BIOS}/{system} -> {SYSTEM} {LATER}" for n, system in (("2 files", "sega_cd"), ("1 file", "sega_saturn"))]
    assert code == 2 and of(plan, "copy ") == copies and not of(plan, "problem", "warning retroarch")
    [line] = of(plan, "library ")
    assert line.startswith(f"library system files 2 systems, 786.4 KB -> {BIOS} (fits: ")
    assert handheld.copied == [] and not [path for path in handheld.dev.remote_files if path.startswith(BIOS)]  # `plan` copies nothing

    code, text = handheld.run("apply", "--yes")
    said = of(text, "ok library", "ok retroarch: copied", "FAIL")
    assert said[0].startswith("ok library: system files for 2 systems copied in ") and said[1:] == [
        f"ok retroarch: copied 2 files from {BIOS}/sega_cd to {SYSTEM}", f"ok retroarch: copied 1 file from {BIOS}/sega_saturn to {SYSTEM}"]
    held = handheld.dev.remote_files
    assert {name: len(held[f"{SYSTEM}/{name}"]) for name in (*CD, *SATURN)} == {**CD, **SATURN}
    assert handheld.copied == ["bios"]

    _, again = handheld.run("plan")
    assert of(again, "copy ", "library ", "problem", "warning retroarch", "note library") == [] and "from your library" not in again


def test_every_enabled_systems_files_are_asked_for_and_nothing_is_forced(handheld):
    handheld.run("apply", "--yes")
    [copy] = [call for call in handheld.calls if "--json" not in call["argv"]]
    asked = copy["argv"][copy["argv"].index("/") + 1]
    assert set(asked.split(",")) == set(CORES.values()) and copy["serial"] == "FAKE1"
    assert not {"--force", "--yes", "--delete", "clean", "--rsync-dry-run"} & set(copy["argv"])


def test_the_games_not_fitting_keeps_nothing_from_the_apps(handheld):
    handheld.answers(report(bios("sega_cd", CD), games("sega_saturn", "saturn", 900 * GB)))
    code, text = handheld.run("apply", "--yes", kinds="[games, system_files]")
    assert code == 1 and "No games are copied" in text  # the plan's problem
    assert handheld.copied == ["bios"] and of(text, "ok retroarch: copied") == [f"ok retroarch: copied 2 files from {BIOS}/sega_cd to {SYSTEM}"]


def test_one_systems_files_left_behind_doesnt_stop_the_others(handheld):
    handheld.copies(systems=1, exit=1)
    code, text = handheld.run("apply", "--yes")
    [left] = of(text, "FAIL library")
    assert code == 1 and "exit 1" in left and "524.3 KB left for sega_saturn" in left
    assert of(text, "ok retroarch: copied") == [f"ok retroarch: copied 2 files from {BIOS}/sega_cd to {SYSTEM}"]
    assert of(text, "FAIL retroarch") == [f"FAIL retroarch: copying {BIOS}/sega_saturn to {SYSTEM}: 1 file the plan listed can't be"
                                          " copied now, or needn't be; run plan again"]


def test_an_exit_code_of_1_with_nothing_left_is_done(handheld):
    handheld.copies(exit=1)  # the report says what the handheld has, not the exit code
    _, text = handheld.run("apply", "--yes")
    assert len(of(text, "ok library")) == 1 and of(text, "FAIL") == []


@pytest.mark.parametrize("exit, starts", [(0, "ok"), (1, "FAIL")])
def test_no_report_afterwards_is_never_done(handheld, exit, starts):
    handheld.copies(exit=exit, then={"stdout": refusal("adb sees no Android device", "unreachable"), "exit": 1})
    code, text = handheld.run("apply", "--yes")
    [said] = of(text, "ok library", "FAIL library")
    assert said.startswith(f"{starts} library") and said.endswith("reap can't ask what is left: run plan") and " copied " not in said
    assert code == (1 if exit else 2)


def test_ctrl_c_ends_the_run_before_any_app_is_set_up(handheld):
    handheld.copies(systems=1, ctrl_c=True)
    before = handheld.dev.remote_files[CFG]
    code, text = handheld.run("apply", "--yes")
    assert code == 1 and handheld.dev.remote_files[CFG] == before and of(text, "ok retroarch:") == []
    assert of(text, "FAIL library files") == ["FAIL library files: stopped, so settings, obtainium import did not run"]


@pytest.mark.parametrize("answer, folder, says", [
    ({"stdout": refusal("nas is away", "unreachable"), "exit": 1}, BIOS, "note library: couldn't reach your library"),
    ({"stdout": refusal("two removable volumes"), "exit": 1}, BIOS, "problem library: your copy tool refuses: two removable volumes"),
    ({"stdout": report(bios("sega_cd", CD), bios("sega_saturn", SATURN))}, f"{INTERNAL}/BIOS",
     f"problem library: your copy tool puts system files in {BIOS} and settings.folders.system_files is {INTERNAL}/BIOS"),
    ({"stdout": report(bios("sega_cd", CD), bios("sega_saturn", SATURN), card=10 * GB)}, BIOS, "problem library: the system files need"),
])
def test_what_isnt_to_be_copied_isnt_counted_on(handheld, answer, folder, says):
    """The other steps go on, and the settings step goes by the folder as it is."""
    handheld.answers(**answer)
    code, text = handheld.run("plan", folder=folder)
    assert len(of(text, says)) == 1 and code == (2 if says.startswith("note") else 1)
    assert of(text, "copy ") == [] and len(of(text, "warning retroarch sega_cd may not work")) == 1
    assert LATER not in text and of(text, "set retroarch")
