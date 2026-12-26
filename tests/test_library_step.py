"""The library's two steps on a device with a card, against the stand-in tool."""

import io
from types import SimpleNamespace

import pytest

from reap.commands.common import load_configs
from reap.config.resolve import resolve
from reap.context import Context
from reap.device.facts import read_facts
from reap.library.step import NOT_YET, LibraryFilesStep, LibraryGamesStep
from reap.run import Asked, Outcome
from reap.workspace import Workspace
from tests.fakelibrary import CARD, GB, INTERNAL, FakeLibrary, artwork, files, games, refusal, report
from tests.fakes import FakeDevice

MEDIA = f"{INTERNAL}/ES-DE/downloaded_media"
CARD_MEDIA = f"{CARD}/ES-DE/downloaded_media"
ON_CARD = f"settings: {{folders: {{roms: {CARD}/ROMs, system_files: {CARD}/BIOS}}}}\n"
MISSING = "ROMs missing on the source"


@pytest.fixture
def tool(tmp_path):
    return FakeLibrary(tmp_path)


def plans(tmp_path, tool, library="", folders=ON_CARD, media=MEDIA):
    """Both steps' plans with the SNES and the PlayStation on, and what went to the error stream. `media` is ES-DE's artwork
    folder."""
    (tmp_path / "config.yaml").write_text(
        f"systems: {{nintendo_snes: {{enabled: true}}, sony_playstation: {{enabled: true}}}}\n{folders}"
        f"library:\n  command: {tool.command!r}\n{library}", encoding="utf-8")
    ctx = Context(Workspace(tmp_path), None, io.StringIO(), io.StringIO())
    builtin, user = load_configs(ctx)
    device = FakeDevice()
    run = SimpleNamespace(ctx=ctx, device=device, values=resolve(builtin, user, read_facts(device)).values)
    first = LibraryFilesStep().plan(run, {})
    last = LibraryGamesStep(artwork=lambda run, earlier: (media, "no frontend")).plan(run, {"library files": first})
    assert not [command for command in device.commands if command != "getprop"]  # the tool asks the device, not reap
    return SimpleNamespace(first=first, last=last, run=run, said=ctx.err.getvalue())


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
    assert got.first.notes == [NOT_YET] and got.last.notes == []  # said once
    assert got.first.changes and got.first.waiting and got.last.changes and got.last.waiting
    assert [call["argv"][7:] for call in tool.calls] == [
        ["--only", "bios", "--keep-free-gb", "sd=10", "--keep-free-gb", "internal=10"],
        ["--only", "roms", "--only", "media", "--keep-free-gb", "sd=10", "--keep-free-gb", "internal=10", "--esde-dir", "internal"],
    ]
    assert got.said.count("asking your copy tool") == 2


def test_what_apply_and_by_hand_say_of_a_copy(tmp_path, tool):
    tool.answers(report(games("nintendo_snes", "snes", 3 * GB)))
    got = plans(tmp_path, tool)
    copying = f"games for 1 system (3.0 GB) to {CARD}/ROMs"
    assert LibraryGamesStep(artwork=None).apply(got.run, got.last, {}) == [
        Outcome(True, f"library: {copying} not copied: reap doesn't copy yet; run your copy tool", pending=True)]
    assert got.last.asked == [Asked("library", f"copy the {copying} with your copy tool: reap doesn't copy yet", unseen=False)]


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
    assert got.last.problems == ["library: the games need 431.0 GB; the card has 402.0 GB free, keeping 10: short by 39.0 GB."
                                 " No games are copied"]
    assert got.last.lines == [f"  {'warning':<16} library: artwork (5.0 GB) waits for the games, which aren't copied to the card: not copied"]
    assert not got.last.changes and tool.calls[-1]["argv"][-2:] == ["--esde-dir", "sd"]


def test_artwork_on_its_own_storage_goes_though_the_games_dont(tmp_path, tool):
    tool.answers(report(games("sony_playstation", "psx", 431 * GB), artwork("psx", "sony_playstation", 5 * GB)))
    got = plans(tmp_path, tool).last
    assert len(got.problems) == 1 and got.changes
    assert got.lines == [line("artwork", f"1 system, 5.0 GB -> {MEDIA}   (fits: 90.0 GB spare, keeping 10)")]


def test_artwork_that_doesnt_fit_is_a_warning(tmp_path, tool):
    tool.answers(report(artwork("psx", "sony_playstation", 19 * GB), internal=12 * GB))
    got = plans(tmp_path, tool).last
    assert got.lines == [f"  {'warning':<16} library: artwork (19.0 GB) doesn't fit internal storage (12.0 GB free, keeping 10): not copied"]
    assert got.problems == [] and not got.changes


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
        f" settings.folders.system_files to {CARD}/BIOS. No system files are copied until they agree"]
    assert got.last.problems == [
        f"library: your copy tool puts games in {CARD}/ROMs and settings.folders.roms is {INTERNAL}/ROMs: set settings.folders.roms"
        f" to {CARD}/ROMs. No games are copied until they agree"]
    assert not got.first.changes and not got.last.changes


def test_one_systems_folder_that_differs_names_both(tmp_path, tool):
    tool.answers(report(games("sony_playstation", "ps1", 3 * GB)))
    assert plans(tmp_path, tool).last.problems == [
        f"library: your copy tool puts games in {CARD}/ROMs/ps1, and reap's folder for them is {CARD}/ROMs/psx. No games are copied"
        " until they agree"]


def test_artwork_the_tool_cant_put_where_es_de_looks_is_a_note(tmp_path, tool):
    tool.answers(report(artwork("snes", "nintendo_snes", GB)))
    got = plans(tmp_path, tool, media=f"{INTERNAL}/Media").last
    assert got.notes == [f"library: your copy tool puts artwork in {MEDIA} and ES-DE looks in {INTERNAL}/Media: not copied"]
    assert got.problems == [] and not got.changes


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
