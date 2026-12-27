"""The library's steps on a device with a card, against the stand-in tool."""

import io
import os
import signal
from types import SimpleNamespace

import pytest

from reap.commands.common import load_configs
from reap.config.resolve import resolve
from reap.context import Context
from reap.device.facts import read_facts
from reap.library import record, tool as caller
from reap.library.step import ArtworkFolder, LibraryArtworkStep, LibraryFilesStep, LibraryGamesStep
from reap.run import Asked, Outcome, StepPlan
from reap.workspace import Workspace
from tests.fakelibrary import CARD, GB, INTERNAL, FakeLibrary, Watched, artwork, files, games, refusal, report
from tests.fakes import FakeDevice

MEDIA = f"{INTERNAL}/ES-DE/downloaded_media"
CARD_MEDIA = f"{CARD}/ES-DE/downloaded_media"
ON_CARD = f"settings: {{folders: {{roms: {CARD}/ROMs, system_files: {CARD}/BIOS}}}}\n"
MISSING = "ROMs missing on the source"


@pytest.fixture
def tool(tmp_path):
    return FakeLibrary(tmp_path)


def plans(tmp_path, tool, library="", folders=ON_CARD, media=MEDIA, set_by=None, lines=(), snes="", psx=""):
    """The three steps' plans with the SNES and the PlayStation on, and what went to the error stream. `media` is ES-DE's artwork
    folder, `set_by` the line that names it, and `lines` what `plan` says of pointing ES-DE there; `snes` and `psx` are the sets picked."""
    picked = [f", library: {{set: {name}}}" if name else "" for name in (snes, psx)]
    (tmp_path / "config.yaml").write_text(
        f"systems: {{nintendo_snes: {{enabled: true{picked[0]}}}, sony_playstation: {{enabled: true{picked[1]}}}}}\n{folders}"
        f"library:\n  command: {tool.command!r}\n{library}", encoding="utf-8")
    ctx = Context(Workspace(tmp_path), None, io.StringIO(), io.StringIO())
    builtin, user = load_configs(ctx)
    device = FakeDevice()
    facts = read_facts(device)
    resolved = resolve(builtin, user, facts)
    run = SimpleNamespace(ctx=ctx, device=device, facts=facts, resolved=resolved, values=resolved.values)
    first = LibraryFilesStep().plan(run, {})
    earlier = {"library files": first}
    earlier["library artwork"] = LibraryArtworkStep(artwork=lambda run, earlier: ArtworkFolder(media, "no frontend", set_by, lines)).plan(run, earlier)
    last = LibraryGamesStep().plan(run, earlier)
    assert not [command for command in device.commands if command != "getprop"]  # the tool asks the device, not reap
    return SimpleNamespace(first=first, point=earlier["library artwork"], last=last, run=run, said=ctx.err.getvalue())


@pytest.fixture(autouse=True)
def no_wait_for_the_lock(monkeypatch):
    monkeypatch.setattr("reap.library.record.sleep", lambda seconds: None)


def folder(tmp_path):
    """Where the device's record and lock are."""
    return tmp_path / "var" / "devices" / "THOR0001"


def copied(tmp_path, tool, *transfers, card=402 * GB, **given):
    """The games step planned and applied: its outcomes, and what it printed for you and beside that."""
    tool.answers(report(*transfers, card=card))
    got = plans(tmp_path, tool, **given)
    return LibraryGamesStep().apply(got.run, got.last, {"library files": got.first}), got.run.ctx


def line(what, text):
    return f"  {'library':<16} {what:<14} {text}"


def test_everything_still_to_copy(tmp_path, tool):
    tool.answers(report(
        files("sony_playstation", 2 * GB), games("nintendo_snes", "snes", 3 * GB), games("sony_playstation", "psx", 97 * GB),
        artwork("snes", "nintendo_snes", 5 * GB)))
    got = plans(tmp_path, tool)
    assert got.first.lines == [line("system files", f"1 system, 2.0 GB -> {CARD}/BIOS   (fits: 390.0 GB spare, keeping 10)")]
    assert got.last.lines == [
        line("games", f"2 systems, 100.0 GB -> {CARD}/ROMs   (fits: 290.0 GB spare, keeping 10)"),  # less the system files
        line("artwork", f"1 system, 5.0 GB -> {MEDIA}   (fits: 90.0 GB spare, keeping 10)"),
    ]
    assert got.first.notes == got.first.asked == got.last.notes == []
    assert got.first.changes and not got.first.waiting and got.last.changes and not got.last.waiting
    assert [call["argv"][7:] for call in tool.calls] == [
        ["--only", "bios", "--keep-free-gb", "sd=10", "--keep-free-gb", "internal=10"],
        ["--only", "roms", "--only", "media", "--keep-free-gb", "sd=10", "--keep-free-gb", "internal=10", "--esde-dir", "internal"],
    ]
    assert got.said.count("asking your copy tool") == 2


def test_the_system_files_are_copied_by_themselves(tmp_path, tool, monkeypatch):
    times = iter([0, 181])
    monkeypatch.setattr("reap.library.tool.monotonic", lambda: next(times))
    tool.answers(report(files("sony_playstation", 2 * GB), games("nintendo_snes", "snes", 900 * GB)))  # no room for the games
    got = plans(tmp_path, tool)
    assert LibraryFilesStep().apply(got.run, got.first, {}) == [Outcome(True, "library: system files for 1 system copied in 3 min 1 s")]
    assert tool.copied == ["bios"] and got.last.problems
    assert got.run.ctx.out.getvalue().splitlines() == [
        "  the system files copy starts now: 2.0 GB. Ctrl-C stops it; the next apply goes on from there"]
    assert plans(tmp_path, tool).first.idle


def test_the_librarys_system_files_are_named_with_their_sizes_while_any_is_left(tmp_path, tool):
    tool.answers(report(files("sony_playstation", 8), files("nintendo_snes", 5, 0)))  # the SNES's are there already
    whole = (f"{CARD}/BIOS", {"sony_playstation/sub/a.bin": 8, "nintendo_snes/sub/a.bin": 5})
    assert plans(tmp_path, tool).first.data.system_files == whole
    tool.answers(report(files("sony_playstation", 8), files("nintendo_snes", 5, 0), card=0))
    got = plans(tmp_path, tool).first
    assert got.data.system_files == whole and got.data.copies == []  # no room: known, and not to be copied
    tool.answers(report(files("nintendo_snes", 5, 0), games("sony_playstation", "psx", GB)))
    got = plans(tmp_path, tool)
    assert got.first.data.system_files is None and got.last.data.system_files is None
    tool.answers(report(files("sony_playstation", 8)))
    assert plans(tmp_path, tool, folders="").first.data.system_files is None  # another folder than reap's


def test_the_games_are_copied_and_then_the_artwork(tmp_path, tool, monkeypatch):
    times = iter([0, 4920, 5000, 5364])
    monkeypatch.setattr("reap.library.tool.monotonic", lambda: next(times))
    outcomes, ctx = copied(
        tmp_path, tool, games("nintendo_snes", "snes", 3 * GB), games("sony_playstation", "psx", 97 * GB, 95 * GB),
        artwork("snes", "nintendo_snes", 5 * GB))
    assert outcomes == [Outcome(True, "library: games for 2 systems copied in 1 h 22 min"),
                        Outcome(True, "library: artwork for 1 system copied in 6 min 4 s")]
    assert tool.copied == ["roms", "media"]
    asked, copying = tool.calls[-4]["argv"], tool.calls[-4]
    assert asked == ["copy", "android", "/", "nintendo_snes,sony_playstation", "--adb", "--only", "roms", "--keep-free-gb", "sd=10",
                     "--keep-free-gb", "internal=10"]
    assert copying["serial"] == "FAKE1" and tool.calls[-2]["argv"][-2:] == ["--esde-dir", "internal"]
    assert ctx.out.getvalue().splitlines() == [
        "  the games copy starts now: 98.0 GB. Ctrl-C stops it; the next apply goes on from there",
        "  the artwork copy starts now: 5.0 GB. Ctrl-C stops it; the next apply goes on from there"]
    kept = record.load(folder(tmp_path))
    assert {kind: each.bytes for kind, each in kept.kinds.items()} == {"system_files": 0, "games": 0, "artwork": 0}
    assert kept.speed == round(98 * GB / 4920)  # the games' alone
    again = plans(tmp_path, tool)
    assert again.last.lines == [] and not again.last.changes and again.last.idle


def test_what_is_yours_to_do_is_named_as_the_copy_starts(tmp_path, tool):
    tool.answers(report(games("nintendo_snes", "snes", 3 * GB)))
    got = plans(tmp_path, tool)
    earlier = {"library files": got.first, "settings": StepPlan("settings", asked=[Asked("esde", "pick it", unseen=False)])}
    LibraryGamesStep().apply(got.run, got.last, earlier)
    assert "3.0 GB. What is listed above is yours to do meanwhile. Ctrl-C stops it" in got.run.ctx.out.getvalue()
    earlier["settings"].asked = [Asked("esde", "pick it", unseen=True, told=True)]  # an earlier run listed it, and this one didn't
    LibraryGamesStep().apply(got.run, got.last, earlier)
    assert "listed above" not in got.run.ctx.out.getvalue().splitlines()[-1]
    earlier["settings"].asked = [Asked("library", "run it again once reap can see your library", unseen=True)]  # not while it copies
    LibraryGamesStep().apply(got.run, got.last, earlier)
    assert "listed above" not in got.run.ctx.out.getvalue().splitlines()[-1]


def test_ctrl_c_stops_the_copy_and_the_next_run_goes_on(tmp_path, tool):
    mine = signal.getsignal(signal.SIGINT)
    tool.copies(systems=1, ctrl_c=True)
    [stopped, never], ctx = copied(
        tmp_path, tool, games("nintendo_snes", "snes", 3 * GB), games("sony_playstation", "psx", 97 * GB),
        artwork("snes", "nintendo_snes", 5 * GB))
    assert stopped == Outcome(
        False, "library: you stopped the games copy with 97.0 GB left for 1 system: the next apply goes on from there", stopped=True)
    assert never == Outcome(False, f"library: artwork for 1 system (5.0 GB) to {MEDIA} not copied: you stopped the run")
    assert tool.copied == ["roms"] and signal.getsignal(signal.SIGINT) is mine
    assert "Ctrl-C again leaves that out" in ctx.err.getvalue()
    assert plans(tmp_path, tool).last.lines[0].startswith(line("games", f"1 system, 97.0 GB of 100.0 GB still to copy -> {CARD}/ROMs"))


def test_ctrl_c_counts_however_the_tool_ends(tmp_path, tool):
    tool.copies(systems=0, ctrl_c=True, exit=1)
    [outcome], _ = copied(tmp_path, tool, games("nintendo_snes", "snes", 3 * GB))
    assert outcome.stopped and "you stopped the games copy" in outcome.message
    tool.copies(ctrl_c=True, exit=0)  # it was done just then
    done, never = copied(tmp_path, tool, games("nintendo_snes", "snes", 3 * GB), artwork("snes", "nintendo_snes", GB))[0]
    assert done.ok and done.stopped and never.message.endswith("not copied: you stopped the run")


def test_exit_130_is_ctrl_c_too(tmp_path, tool):
    """Under `ssh -t` the key goes to the library's machine, and reap gets no signal."""
    tool.copies(systems=0, exit=130)
    [outcome], _ = copied(tmp_path, tool, games("nintendo_snes", "snes", 3 * GB))
    assert outcome.stopped and outcome.message.startswith("library: you stopped the games copy with 3.0 GB left")


def test_ctrl_c_while_reap_asks_what_is_left(tmp_path, tool, monkeypatch):
    tool.answers(report(games("nintendo_snes", "snes", 3 * GB)))
    got = plans(tmp_path, tool)

    def pressed(*given):
        raise KeyboardInterrupt
    monkeypatch.setattr("reap.library.step.ask", pressed)
    tool.copies(systems=0, ctrl_c=True)
    assert LibraryGamesStep().apply(got.run, got.last, {}) == [
        Outcome(False, "library: you stopped the games copy and reap can't ask what is left: run plan", stopped=True)]
    tool.copies()
    assert LibraryGamesStep().apply(got.run, got.last, {}) == [  # the copy was over: the run ends all the same
        Outcome(True, "library: the games copy ended (exit 0) and reap can't ask what is left: run plan", pending=True, stopped=True)]


def test_a_transfer_that_fails_leaves_the_others_and_is_named(tmp_path, tool):
    tool.copies(systems=1, exit=1)
    [roms, media], _ = copied(
        tmp_path, tool, games("nintendo_snes", "snes", 3 * GB), games("sony_playstation", "psx", 4 * GB),
        artwork("snes", "nintendo_snes", 5 * GB))
    assert roms == Outcome(False, "library: the games copy ended (exit 1) with 4.0 GB left for sony_playstation: the next apply goes on"
                                  " from there")
    assert media.ok and tool.copied == ["roms", "media"]


def test_an_exit_of_0_with_something_left_is_no_success(tmp_path, tool):
    tool.copies(systems=0)
    [outcome], _ = copied(tmp_path, tool, games("nintendo_snes", "snes", 3 * GB))
    assert not outcome.ok and "ended (exit 0) with 3.0 GB left for nintendo_snes" in outcome.message


@pytest.mark.parametrize("then", [
    {"stdout": refusal("adb sees no Android device", "unreachable"), "exit": 1},
    {"stdout": "", "exit": 1},
])
def test_no_report_to_be_had_afterwards(tmp_path, tool, then):
    transfers = games("nintendo_snes", "snes", 3 * GB), artwork("snes", "nintendo_snes", 5 * GB)
    tool.copies(exit=1, then=then)
    [stopped, never], _ = copied(tmp_path, tool, *transfers)
    assert stopped == Outcome(False, "library: the games copy stopped (exit 1) and reap can't ask what is left: run plan")
    assert never == Outcome(False, f"library: artwork for 1 system (5.0 GB) to {MEDIA} not copied: reap can't tell what became of the games copy")
    assert tool.copied == ["roms"]
    tool.copies(then=then)
    [ended], _ = copied(tmp_path, tool, transfers[0])
    assert ended == Outcome(True, "library: the games copy ended (exit 0) and reap can't ask what is left: run plan", pending=True)
    tool.copies(ctrl_c=True, exit=0, then=then)
    [stopped], _ = copied(tmp_path, tool, transfers[0])
    assert not stopped.ok and stopped.stopped


def test_a_folder_the_library_lost_meanwhile_counts_as_left(tmp_path, tool):
    tool.copies(then={"stdout": report(games("nintendo_snes", "snes", 3 * GB, 0), not_copied=[("roms", "sony_playstation", MISSING)])})
    [outcome], _ = copied(tmp_path, tool, games("nintendo_snes", "snes", 3 * GB), games("sony_playstation", "psx", 4 * GB))
    assert not outcome.ok and "with 4.0 GB left for sony_playstation" in outcome.message
    assert outcome.message.endswith("Your library's machine no longer has the games of sony_playstation: is the library's disk mounted?")
    tool.copies(then={"stdout": report(not_copied=[("roms", "nintendo_snes", MISSING), ("roms", "sony_playstation", MISSING)])})
    [outcome], _ = copied(tmp_path, tool, games("nintendo_snes", "snes", 3 * GB), games("sony_playstation", "psx", 4 * GB))
    assert not outcome.ok and "with 7.0 GB left for nintendo_snes and sony_playstation" in outcome.message  # all of it gone is no better


def test_a_tool_that_no_longer_starts(tmp_path, tool, monkeypatch):
    tool.answers(report(games("nintendo_snes", "snes", 3 * GB), artwork("snes", "nintendo_snes", 5 * GB)))
    got = plans(tmp_path, tool)
    got.run.values["library"]["command"] = "no-such-tool-anywhere"
    [outcome, never] = LibraryGamesStep().apply(got.run, got.last, {})
    assert not outcome.ok and "your copy tool can't be started: no-such-tool-anywhere" in outcome.message
    assert not never.ok and never.message.endswith("not copied: your copy tool didn't start")
    assert record.holder(folder(tmp_path)) is None


def test_the_tool_has_the_terminal_and_its_lines_go_through_untouched(tmp_path, tool, capfd):
    tool.answers(report(games("nintendo_snes", "snes", GB)))
    tool.copies(says="[1/1] roms\r  0.5 GB of 1.0 GB\r")
    got = plans(tmp_path, tool)
    capfd.readouterr()
    LibraryGamesStep().apply(got.run, got.last, {})
    assert capfd.readouterr().out == "[1/1] roms\r  0.5 GB of 1.0 GB\r"
    assert "roms" not in got.run.ctx.out.getvalue()


def test_a_copy_running_elsewhere_leaves_the_library_out(tmp_path, tool):
    tool.answers(report(games("nintendo_snes", "snes", 3 * GB)))
    ready = plans(tmp_path, tool)
    asked = len(tool.calls)
    with record.hold(folder(tmp_path)):
        got = plans(tmp_path, tool)
        [note] = got.first.notes
        assert note.startswith(f"library: reap is copying to this device now (begun by process {os.getpid()} at ") and note.endswith("left out of this run")
        assert got.first.unchecked and got.last.notes == got.last.lines == got.first.asked == [] and not got.last.changes
        [left] = LibraryGamesStep().apply(ready.run, ready.last, {})  # it began after this run's plan
        assert left.ok and left.message.startswith(f"library: reap is copying to this device now (begun by process {os.getpid()} at ")
        assert len(tool.calls) == asked
    assert plans(tmp_path, tool).last.lines


def test_the_lock_is_held_while_the_tool_copies(tmp_path, tool, monkeypatch):
    held = []

    def copy(*given):
        held.extend([record.holder(folder(tmp_path)), os.fstat(given[-1]).st_ino])  # the lock's file, for the tool to hold too
        return caller.Ended(0, False, 1)
    monkeypatch.setattr("reap.library.step.copy", copy)
    copied(tmp_path, tool, games("nintendo_snes", "snes", 3 * GB))
    assert held[0].startswith(f"begun by process {os.getpid()}") and held[1] == (folder(tmp_path) / "library.lock").stat().st_ino
    assert record.holder(folder(tmp_path)) is None


def test_a_time_once_there_is_a_speed(tmp_path, tool):
    record.save(folder(tmp_path), {}, 100 * 10**6)
    tool.answers(report(games("nintendo_snes", "snes", 3 * GB), artwork("snes", "nintendo_snes", 5 * GB)))
    roms, media = plans(tmp_path, tool).last.lines
    assert roms.endswith("spare, keeping 10; about 30 s at the last copy's 100.0 MB/s)") and "about" not in media


@pytest.mark.parametrize("seconds, speed", [(100, 3 * GB // 100), (1, None)])  # the second is faster than any cable
def test_the_speed_is_of_what_was_sent(tmp_path, tool, monkeypatch, seconds, speed):
    times = iter([0, seconds])
    monkeypatch.setattr("reap.library.tool.monotonic", lambda: next(times))
    tool.copies(systems=1)
    copied(tmp_path, tool, games("nintendo_snes", "snes", 3 * GB), games("sony_playstation", "psx", 97 * GB))
    assert record.load(folder(tmp_path)).speed == speed


def test_what_reap_said_is_out_before_the_tool_speaks(tmp_path, tool, monkeypatch):
    out = Watched()
    monkeypatch.setattr("reap.library.step.copy", lambda *given: out.seen() or caller.Ended(0, False, 1))
    tool.answers(report(games("nintendo_snes", "snes", 3 * GB)))
    got = plans(tmp_path, tool)
    got.run.ctx.out = out
    LibraryGamesStep().apply(got.run, got.last, {})
    assert "the games copy starts now" in out.at_once


def test_a_small_copy_gives_no_speed(tmp_path, tool):
    copied(tmp_path, tool, games("nintendo_snes", "snes", 10**8))
    assert record.load(folder(tmp_path)).speed is None


def test_nothing_left_is_no_line_and_no_change(tmp_path, tool):
    tool.answers(report(files("sony_playstation", 8, 0), games("nintendo_snes", "snes", 3 * GB, 0), artwork("snes", "nintendo_snes", 5, 0),
                        card=0, internal=0))  # a full card is no problem when nothing is to be copied to it
    got = plans(tmp_path, tool)
    for plan in (got.first, got.last):
        assert plan.idle and not plan.changes and plan.lines == plan.notes == plan.problems == plan.asked == []


def test_part_of_it_already_there(tmp_path, tool):
    tool.answers(report(games("nintendo_snes", "snes", 3 * GB, 0), games("sony_playstation", "psx", 97 * GB, 7 * GB)))
    assert plans(tmp_path, tool).last.lines == [
        line("games", f"1 system, 7.0 GB of 100.0 GB still to copy -> {CARD}/ROMs   (fits: 385.0 GB spare, keeping 10)")]


def test_the_games_dont_fit_and_artwork_beside_them_waits(tmp_path, tool):
    tool.answers(report(games("sony_playstation", "psx", 431 * GB), artwork("psx", "sony_playstation", 5 * GB, root=CARD_MEDIA)))
    got = plans(tmp_path, tool, media=CARD_MEDIA)
    assert got.last.notes == ["library: games on the device that are of a set you no longer copy count against the room; your copy tool's"
                              " `leftovers` lists them"]
    assert got.last.problems == ["library: the games need 431.0 GB; the card has 402.0 GB free, keeping 10: short by 39.0 GB."
                                 " No games are copied. The largest is sony_playstation 431.0 GB (best, its only set)."
                                 " systems.<system>.library.set picks another set, or `none` of a system's games"]
    assert got.last.lines == [f"  {'warning':<16} library: artwork (5.0 GB) waits for the games, which aren't copied to the card: not copied"]
    assert not got.last.changes and tool.calls[-1]["argv"][-2:] == ["--esde-dir", "sd"]


def test_artwork_on_its_own_storage_goes_though_the_games_dont(tmp_path, tool):
    tool.answers(report(games("sony_playstation", "psx", 431 * GB), artwork("psx", "sony_playstation", 5 * GB)))
    got = plans(tmp_path, tool).last
    assert len(got.problems) == 1 and got.changes
    assert got.lines == [line("artwork", f"1 system, 5.0 GB -> {MEDIA}   (fits: 90.0 GB spare, keeping 10)")]


def test_games_that_dont_fit_name_the_largest_with_their_sets(tmp_path, tool):
    tool.answers(report(games("nintendo_snes", "snes", 30 * GB, 20 * GB, all=60 * GB, tidy=9 * GB),
                        games("sony_playstation", "psx", 431 * GB, minimal=23 * GB)))
    got = plans(tmp_path, tool).last
    [problem] = got.problems
    assert ("The largest are sony_playstation 431.0 GB (best; minimal is 23.0 GB) and nintendo_snes 20.0 GB of 30.0 GB"
            " (best; tidy is 9.0 GB, all is 60.0 GB). systems.<system>.library.set picks") in problem
    got = plans(tmp_path, tool, psx="minimal").last
    assert got.problems == [] and got.lines[0].startswith(line("games", f"2 systems, 43.0 GB of 53.0 GB still to copy -> {CARD}/ROMs"))
    assert [word for word in tool.calls[-1]["argv"] if "=" in word][0] == "sony_playstation=minimal"


def test_a_system_with_no_set_keeps_its_system_files_and_loses_its_games_and_artwork(tmp_path, tool):
    tool.answers(report(files("sony_playstation", 8), games("sony_playstation", "psx", 431 * GB), games("nintendo_snes", "snes", GB),
                        artwork("psx", "sony_playstation", GB), artwork("snes", "nintendo_snes", GB)))
    got = plans(tmp_path, tool, psx="none")
    assert got.first.data.copies[0].systems == 1 and [copying.systems for copying in got.last.data.copies] == [1, 1]
    outcomes = LibraryGamesStep().apply(got.run, got.last, {"library files": got.first})
    assert [outcome.ok for outcome in outcomes] == [True, True]
    assert {call["argv"][3] for call in tool.calls} == {"nintendo_snes,sony_playstation", "nintendo_snes"}
    assert not [call for call in tool.calls if "--rom-variant" in call["argv"]]
    asked = len(tool.calls)
    got = plans(tmp_path, tool, snes="none", psx="None")
    assert got.last.idle and got.last.notes == [] and len(tool.calls) == asked + 1  # only the system files are asked about


def test_a_picked_set_goes_with_the_copy_too(tmp_path, tool):
    [outcome], _ = copied(tmp_path, tool, games("sony_playstation", "psx", 431 * GB, minimal=23 * GB), psx="minimal")
    assert outcome.ok
    assert ["--rom-variant" in call["argv"] for call in tool.calls] == [False, True, True, True]  # system files, games, the copy, what is left


def test_a_set_the_library_hasnt_is_the_tools_to_refuse(tmp_path, tool):
    tool.answers(report(games("sony_playstation", "psx", GB)))
    got = plans(tmp_path, tool, psx="huge").last
    assert got.problems == ["library: your copy tool refuses: sony_playstation has no `huge` ROM directory"] and not got.changes


FULL = f"  {'warning':<16} library: artwork (19.0 GB) doesn't fit internal storage (12.0 GB free, keeping 10): not copied"


def test_artwork_that_doesnt_fit_is_a_warning_with_the_line_that_moves_it(tmp_path, tool):
    def said(roms, **given):
        tool.answers(report(games("nintendo_snes", "snes", roms), artwork("psx", "sony_playstation", 19 * GB), internal=12 * GB))
        got = plans(tmp_path, tool, **given).last
        assert "media" not in tool.copied and not [copying for copying in got.data.copies if copying.kind == "artwork"]
        return got.lines[-1]
    assert said(373 * GB) == f"{FULL}. It fits the card: library.artwork: card"  # the 19 GB the games leave, to the byte
    assert said(374 * GB) == FULL
    assert said(431 * GB) == FULL  # the games don't fit there either: artwork would only wait for them
    assert said(GB, set_by="apps.esde.raw") == f"{FULL}. It fits the card, and apps.esde.raw says where it goes"
    tool.answers(report(files("nintendo_snes", 30 * GB), artwork("psx", "sony_playstation", 19 * GB), internal=12 * GB, card=39 * GB))
    assert plans(tmp_path, tool).last.lines == [FULL]  # the room on the card is what the system files lack


def test_artwork_that_doesnt_fit_the_card_can_go_to_internal_storage(tmp_path, tool):
    tool.answers(report(artwork("psx", "sony_playstation", 19 * GB), card=12 * GB))
    [line] = plans(tmp_path, tool, media=CARD_MEDIA).last.lines
    assert line.endswith("doesn't fit the card (12.0 GB free, keeping 10): not copied. It fits internal storage: library.artwork: internal")


POINTS = ("  set              esde           es_settings.xml ...",)


def pointed(tmp_path, tool, *transfers, card=402 * GB, **given):
    """Whether `plan` points ES-DE at the card's artwork folder, with these on their way."""
    tool.answers(report(*transfers, card=card))
    got = plans(tmp_path, tool, media=CARD_MEDIA, lines=POINTS, **given)
    assert got.point.changes == (not got.point.idle) == (got.point.lines == [*POINTS]) and POINTS[0] not in got.last.lines
    return got.point.changes


def test_es_de_is_pointed_at_the_artwork_only_where_it_will_be(tmp_path, tool):
    media = artwork("psx", "sony_playstation", 19 * GB, root=CARD_MEDIA)
    assert pointed(tmp_path, tool, media)
    assert pointed(tmp_path, tool, artwork("psx", "sony_playstation", 19 * GB, 0, root=CARD_MEDIA))  # all of it is there already
    assert not pointed(tmp_path, tool)  # the library has none
    assert not pointed(tmp_path, tool, media, card=12 * GB)
    assert not pointed(tmp_path, tool, media, games("sony_playstation", "psx", 431 * GB))  # it waits for the games
    assert not pointed(tmp_path, tool, media, psx="none", snes="none")
    tool.answers(refusal("away", "unreachable"), exit=1)
    assert not plans(tmp_path, tool, media=CARD_MEDIA, lines=POINTS).point.changes


def test_es_de_isnt_pointed_anywhere_while_another_run_copies(tmp_path, tool):
    tool.answers(report(artwork("snes", "nintendo_snes", GB, 0, root=CARD_MEDIA)))
    got = plans(tmp_path, tool, media=CARD_MEDIA, lines=POINTS)
    wrote = Outcome(True, "esde: wrote 1 key")
    step = LibraryArtworkStep(artwork=None, point=lambda run, earlier: wrote)
    with record.hold(folder(tmp_path)):
        [left] = step.apply(got.run, got.point, {})
        assert not plans(tmp_path, tool, media=CARD_MEDIA, lines=POINTS).point.changes
    assert left.ok and "left to that copy" in left.message and step.apply(got.run, got.point, {}) == [wrote]


def test_artwork_isnt_copied_where_es_de_doesnt_look(tmp_path, tool):
    tool.answers(report(games("nintendo_snes", "snes", GB), artwork("snes", "nintendo_snes", GB)))
    got = plans(tmp_path, tool)
    outcomes = LibraryGamesStep(missed=lambda run, earlier: "it looks elsewhere").apply(got.run, got.last, {})
    assert outcomes[0] == Outcome(False, f"library: artwork for 1 system (1.0 GB) to {MEDIA} not copied: it looks elsewhere")
    assert outcomes[1].ok and tool.copied == ["roms"]


def test_artwork_for_a_card_that_isnt_in_doesnt_stop_the_games(tmp_path, tool):
    tool.answers(report(games("nintendo_snes", "snes", GB, root=f"{INTERNAL}/ROMs"), card=None))
    got = plans(tmp_path, tool, folders="", media=CARD_MEDIA)
    assert got.last.notes == [f"library: artwork isn't copied: ES-DE looks in {CARD_MEDIA}, and this device has no card."
                              " library.artwork: internal has it copied to internal storage"]
    assert len(got.last.lines) == 1 and "--esde-dir" not in tool.calls[-1]["argv"]
    assert plans(tmp_path, tool, folders="", media=CARD_MEDIA, set_by="apps.esde.raw").last.notes[0].endswith("no card. apps.esde.raw says so")


def test_a_device_with_no_card_shares_internal_storage_between_the_three(tmp_path, tool):
    tool.answers(report(
        files("sony_playstation", 5 * GB, root=f"{INTERNAL}/BIOS"), games("nintendo_snes", "snes", 60 * GB, root=f"{INTERNAL}/ROMs"),
        artwork("snes", "nintendo_snes", 31 * GB), card=None))
    got = plans(tmp_path, tool, folders="")
    assert got.first.lines == [line("system files", f"1 system, 5.0 GB -> {INTERNAL}/BIOS   (fits: 90.0 GB spare, keeping 10)")]
    assert got.last.lines == [
        line("games", f"1 system, 60.0 GB -> {INTERNAL}/ROMs   (fits: 30.0 GB spare, keeping 10)"),
        f"  {'warning':<16} library: artwork (31.0 GB) doesn't fit internal storage (40.0 GB free, keeping 10): not copied",
    ]


def test_folders_on_another_storage_name_the_line_to_write(tmp_path, tool):
    tool.answers(report(files("sony_playstation", 8), games("nintendo_snes", "snes", 3 * GB)))
    got = plans(tmp_path, tool, folders="")
    assert got.first.problems == [
        f"library: your copy tool puts system files in {CARD}/BIOS and settings.folders.system_files is {INTERNAL}/BIOS: set"
        " settings.folders.system_files to card:BIOS. No system files are copied until they agree"]
    assert got.last.problems == [
        f"library: your copy tool puts games in {CARD}/ROMs and settings.folders.roms is {INTERNAL}/ROMs: set settings.folders.roms"
        " to card:ROMs. No games are copied until they agree"]
    assert not got.first.changes and not got.last.changes


@pytest.mark.parametrize("card", [402 * GB, None])  # beside a card, and on a device with none
def test_a_folder_that_isnt_on_the_card_is_named_whole(tmp_path, tool, card):
    tool.answers(report(games("nintendo_snes", "snes", 3 * GB, root=f"{INTERNAL}/Games"), card=card))
    [problem] = plans(tmp_path, tool, folders="").last.problems
    assert f"set settings.folders.roms to {INTERNAL}/Games. No games" in problem


def test_one_systems_folder_that_differs_names_both(tmp_path, tool):
    tool.answers(report(games("sony_playstation", "ps1", 3 * GB)))
    assert plans(tmp_path, tool).last.problems == [
        f"library: your copy tool puts games in {CARD}/ROMs/ps1, and reap's folder for them is {CARD}/ROMs/psx. No games are copied"
        " until they agree"]


def test_artwork_the_tool_cant_put_where_es_de_looks_is_a_note(tmp_path, tool):
    tool.answers(report(artwork("snes", "nintendo_snes", GB)))
    got = plans(tmp_path, tool, media=f"{INTERNAL}/Media").last
    says = f"library: artwork isn't copied: ES-DE looks in {INTERNAL}/Media, and your copy tool puts it in {MEDIA}"
    assert got.notes == [f"{says}. library.artwork: internal points ES-DE there"] and got.problems == [] and not got.changes
    assert plans(tmp_path, tool, media=f"{INTERNAL}/Media", set_by="apps.esde.raw").last.notes == [says]
    tool.answers(report(artwork("snes", "nintendo_snes", 3 * GB, GB)))
    assert plans(tmp_path, tool, media=f"{INTERNAL}/Media").last.notes == [
        f"{says}, where 2.0 GB of it is already. library.artwork: internal points ES-DE there"]
    tool.answers(report(artwork("snes", "nintendo_snes", 3 * GB), internal=12 * GB))
    assert plans(tmp_path, tool, media=f"{INTERNAL}/Media").last.notes == [says]  # no room there: the line wouldn't help
    tool.answers(report(games("nintendo_snes", "snes", 431 * GB), artwork("snes", "nintendo_snes", GB, root=CARD_MEDIA)))
    assert "library.artwork" not in plans(tmp_path, tool, media=f"{CARD}/Media").last.notes[-1]  # there it would wait for the games
    tool.answers(report(artwork("snes", "nintendo_snes", GB, root=f"{INTERNAL}/Pictures")))  # another tool's own folder
    assert plans(tmp_path, tool, media=f"{INTERNAL}/Media").last.notes == [
        f"library: artwork isn't copied: ES-DE looks in {INTERNAL}/Media, and your copy tool puts it in {INTERNAL}/Pictures"]


def test_library_artwork_beside_a_raw_folder_is_noted(tmp_path, tool):
    says = "library: library.artwork does nothing: apps.esde.raw names ES-DE's artwork folder"
    assert plans(tmp_path, tool, library="  artwork: card\n", set_by="apps.esde.raw").last.notes == [says]
    assert plans(tmp_path, tool, set_by="apps.esde.raw").last.notes == []


def test_no_es_de_no_artwork(tmp_path, tool):
    got = plans(tmp_path, tool, media=None)
    assert got.last.notes == ["library: artwork isn't copied: no frontend"]
    assert "media" not in tool.calls[-1]["argv"] and "--esde-dir" not in tool.calls[-1]["argv"]
    assert plans(tmp_path, tool, library="  copy: [artwork]\n", media=None).last.notes == got.last.notes
    assert len(tool.calls) == 2  # nothing left to ask about


def test_an_unreachable_library_is_one_note_and_isnt_asked_again(tmp_path, tool):
    tool.answers(refusal("could not read nas: timed out", "unreachable"), exit=1)
    got = plans(tmp_path, tool)
    assert got.first.notes == ["library: couldn't reach your library or the device (could not read nas: timed out): not checked"]
    assert got.first.problems == [] and len(tool.calls) == 1
    assert got.last.lines == got.last.notes == got.last.problems == []
    [asked] = got.first.asked
    assert got.first.unchecked and asked.unseen and "nas" in asked.text and not got.last.unchecked


def test_an_unreachable_library_says_what_was_last_reported(tmp_path, tool, monkeypatch):
    monkeypatch.setattr("reap.library.record.now", lambda: "2026-12-25T12:00:00+00:00")
    away = "library: couldn't reach your library or the device (away): not checked"

    def note(**given):
        tool.answers(refusal("away", "unreachable"), exit=1)
        return plans(tmp_path, tool, **given).first.notes
    assert note() == [away]
    record.save(folder(tmp_path), {"system_files": 0})
    assert note() == [f"{away}. It last reported the system files copied on 2026-12-25"]
    record.save(folder(tmp_path), {"games": 0, "artwork": 0})
    assert note() == [f"{away}. It last reported everything copied on 2026-12-25"]
    record.save(folder(tmp_path), {"games": 3 * GB})
    assert note() == [f"{away}. It last reported 3.0 GB still to copy on 2026-12-25"]
    assert note(library="  copy: [system_files]\n") == [f"{away}. It last reported everything copied on 2026-12-25"]


def test_any_other_refusal_or_a_broken_tool_is_a_problem_and_isnt_asked_again(tmp_path, tool):
    tool.answers(refusal("two removable volumes"), exit=1)
    got = plans(tmp_path, tool)
    assert got.first.problems == ["library: your copy tool refuses: two removable volumes"] and got.last.problems == []
    tool.answers("", exit=2, stderr="no such option: --json")
    got = plans(tmp_path, tool)
    assert got.first.problems == ["library: your copy tool gave no report (exit 2: no such option: --json)"] and got.last.problems == []
    assert len(tool.calls) == 2


def test_a_library_whose_every_folder_is_missing_is_never_taken_for_done(tmp_path, tool):
    tool.answers(report(not_copied=[(kind, system, reason) for system in ("nintendo_snes", "sony_playstation") for kind, reason in (
        ("roms", MISSING), ("media", "media missing on the source"))]))
    got = plans(tmp_path, tool, library="  copy: [games, artwork]\n").last
    gone = "library: your library's machine has no folder of {} for any of these systems: is the library's disk mounted? Not checked"
    assert got.notes == [gone.format("games or artwork")] and got.unchecked and len(got.asked) == 1
    tool.answers(report(artwork("snes", "nintendo_snes", GB), not_copied=[
        ("roms", system, MISSING) for system in ("nintendo_snes", "sony_playstation")]))  # the artwork is on another disk
    got = plans(tmp_path, tool).last
    assert gone.format("games") in got.notes and got.unchecked and len(got.lines) == 1


def test_a_layout_with_no_place_for_a_system_is_said(tmp_path, tool):
    tool.answers(report(not_copied=[("bios", "nintendo_snes", "no BIOS dir in this layout"), ("roms", "nintendo_snes", "not in this layout"),
                                    ("media", "nintendo_snes", "not in this layout")]))
    got = plans(tmp_path, tool)
    says = "library: your copy tool has no folder on the device for the {} of nintendo_snes: not copied"
    assert (got.first.notes, got.last.notes) == ([says.format("system files")], [says.format("games")])


def test_what_fits_to_the_byte_is_copied(tmp_path, tool):
    tool.answers(report(games("nintendo_snes", "snes", 392 * GB)))
    assert plans(tmp_path, tool).last.lines == [line("games", f"1 system, 392.0 GB -> {CARD}/ROMs   (fits: 0 B spare, keeping 10)")]


def test_the_systems_left_out_are_named(tmp_path, tool):
    tool.answers(report(files("sony_playstation", 8, 0), games("sony_playstation", "psx", 9, 0), not_copied=[
        ("bios", "nintendo_snes", "no BIOS source"), ("roms", "nintendo_snes", "no source ROMs"),
        ("media", "nintendo_snes", "no source ROMs"), ("media", "sony_playstation", "media missing on the source")]))
    got = plans(tmp_path, tool)
    assert got.first.notes == []  # most systems need no system files
    assert got.last.notes == [  # no artwork for any system that has games: its folder isn't there
        "library: your library's machine has no folder of artwork for any of these systems: is the library's disk mounted? Not checked",
        "library: no games in your library for nintendo_snes"]
    tool.answers(report(games("sony_playstation", "psx", 9, 0), not_copied=[("roms", "nintendo_snes", MISSING)]))
    assert "library: the games of nintendo_snes aren't where your copy tool's config says: not copied" in plans(tmp_path, tool).last.notes


def test_macos_files_are_counted_once(tmp_path, tool):
    tool.answers(report(macos_files=9522))
    got = plans(tmp_path, tool)
    assert got.first.notes == []
    assert got.last.notes == ["library: 9,522 files macOS left on this device; your copy tool's `clean` removes them"]


def test_only_the_kinds_asked_for(tmp_path, tool):
    plans(tmp_path, tool, library="  copy: []\n")
    assert tool.calls == []
    plans(tmp_path, tool, library="  copy: [system_files]\n")
    assert [call["argv"][7:9] for call in tool.calls] == [["--only", "bios"]]
