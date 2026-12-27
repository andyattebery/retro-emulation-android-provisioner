import ast
import itertools
import os
import shlex
import sys
from pathlib import Path

import pytest

import reap.library
from reap.config.library import KINDS, STORAGES, library_of
from reap.errors import LibraryError
from reap.library.report import Refusal
from reap.library import record
from reap.library.tool import arguments, ask, copy, starts
from tests.fakelibrary import GB, FakeLibrary, files, games, refusal, report


def library(command="copy-library", **block):
    return library_of({"library": {"command": command, **block}})


def test_the_defaults_are_all_three_kinds_and_10_gb():
    got = library()
    assert (got.command, got.copy, got.keep_free) == (("copy-library",), KINDS, {"card": 10, "internal": 10})
    assert library(keep_free={"card": 2.5}).keep_free == {"card": 2.5, "internal": 10}
    assert library_of({}) is None and library_of({"library": {"copy": ["games"]}}) is None


def test_a_command_line_is_split_as_a_shell_does_with_home_filled_in(monkeypatch):
    monkeypatch.setenv("HOME", "/home/me")
    monkeypatch.setenv("USERPROFILE", "/home/me")
    assert library("uv run --project ~/copy-library 'copy library'").command == (
        "uv", "run", "--project", "/home/me/copy-library", "copy library")


def test_the_command_line():
    got = arguments(library(keep_free={"card": 2.5}), ["games", "artwork"], ["nintendo_snes", "sony_playstation"], "card")
    assert got == [
        "copy", "android", "/", "nintendo_snes,sony_playstation", "--adb", "--rsync-dry-run", "--json",
        "--only", "roms", "--only", "media", "--keep-free-gb", "sd=2.5", "--keep-free-gb", "internal=10", "--esde-dir", "sd",
    ]


def test_a_set_goes_with_the_games_of_a_system_asked_about():
    got = library_of({"library": {"command": "copy-library"}, "systems": {
        "nintendo_snes": {"library": {"set": "minimal"}}, "sony_playstation": {}, "sega_cd": {"library": {"set": "best"}}}})
    asked = arguments(got, ["games", "artwork"], ["nintendo_snes", "sony_playstation"], "card")
    assert [word for word in asked if "=" in word][0] == "nintendo_snes=minimal" and asked.count("--rom-variant") == 1
    assert "--rom-variant" not in arguments(got, ["artwork"], ["nintendo_snes"], "card") + arguments(got, ["system_files"], ["nintendo_snes"])


def test_every_command_line_only_asks_or_only_copies():
    """docs/topics/library.md#what-reap-never-does: a report always with the dry run; never --force, never `clean`."""
    for count in range(1, len(KINDS) + 1):
        for kinds, storage, copying in itertools.product(itertools.combinations(KINDS, count), (None, *STORAGES), (False, True)):
            words = arguments(library(), kinds, ["nintendo_snes"], storage, copying)
            assert words[0] == "copy" and "--adb" in words
            assert {"--rsync-dry-run", "--json"} & set(words) == (set() if copying else {"--rsync-dry-run", "--json"})
            assert not {"--force", "--yes", "--delete", "clean"} & set(words)


def test_a_copy_is_the_command_of_its_report():
    asked = arguments(library(), ["artwork"], ["nintendo_snes"], "card")
    copies = arguments(library(), ["artwork"], ["nintendo_snes"], "card", copying=True)
    assert copies == [word for word in asked if word not in ("--rsync-dry-run", "--json")]


def test_a_copy_has_reaps_own_terminal(tmp_path):
    """Asked of the tool itself, with a terminal of the test's own in reap's place."""
    script = tmp_path / "tool.py"
    script.write_text("import os, pathlib\npathlib.Path(__file__).with_name('said').write_text(str([os.isatty(n) for n in (0, 1, 2)]))\n")
    ours, theirs = os.openpty()
    kept = [os.dup(number) for number in (0, 1, 2)]
    try:
        for number in (0, 1, 2):
            os.dup2(theirs, number)
        ended = copy(library(shlex.join([sys.executable, str(script)])), "FAKE1", "games", ["nintendo_snes"])
    finally:
        for number, old in enumerate(kept):
            os.dup2(old, number)
            os.close(old)
        os.close(ours)
        os.close(theirs)
    assert (ended.code, ended.stopped) == (0, False) and (tmp_path / "said").read_text() == "[True, True, True]"


def test_the_tool_can_still_be_stopped_when_reap_is_stopped(tmp_path):
    """A signal reap ignored would be ignored by the tool too: Ctrl-C could then not end it."""
    script = tmp_path / "tool.py"
    script.write_text("import signal, sys\nsys.exit(7 if signal.getsignal(signal.SIGINT) is signal.default_int_handler else 8)\n")
    assert copy(library(shlex.join([sys.executable, str(script)])), "FAKE1", "games", ["nintendo_snes"]).code == 7


def test_a_tool_the_signal_itself_ended_was_stopped(tmp_path):
    script = tmp_path / "tool.py"
    script.write_text("import os, signal\nsignal.signal(signal.SIGINT, signal.SIG_DFL)\nos.kill(os.getpid(), signal.SIGINT)\n")
    ended = copy(library(shlex.join([sys.executable, str(script)])), "FAKE1", "games", ["nintendo_snes"])
    assert ended.stopped and ended.code < 0


def test_the_tool_holds_the_lock_too(tmp_path):
    """So one that goes on after reap was killed still counts."""
    script = tmp_path / "tool.py"
    script.write_text("import os, sys\nos.fstat(int(sys.argv[4]))\n")  # an error, and exit 1, for a file it doesn't have
    command = library(shlex.join([sys.executable, str(script)]))
    with record.hold(tmp_path) as lock:
        assert copy(command, "FAKE1", "games", [str(lock)], None, lock).code == 0
        assert copy(command, "FAKE1", "games", [str(lock)]).code == 1


def test_the_library_fetches_nothing():
    for path in Path(reap.library.__file__).parent.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = [alias.name for alias in node.names] if isinstance(node, (ast.Import, ast.ImportFrom)) else []
            names += [node.module or ""] if isinstance(node, ast.ImportFrom) else []
            assert not [name for name in names if name in ("reap.net", "net") or name.startswith(("urllib", "http", "socket"))], path


def test_ask_names_the_device_and_reads_the_report(tmp_path):
    tool = FakeLibrary(tmp_path)
    tool.answers(report(games("nintendo_snes", "snes", GB), files("nintendo_snes", 8)))
    got = ask(library(tool.command), "FAKE1", ["games"], ["nintendo_snes"])
    assert [each.kind for each in got.transfers] == ["games"]
    [call] = tool.calls
    assert call["serial"] == "FAKE1" and call["argv"][:4] == ["copy", "android", "/", "nintendo_snes"]


def test_the_tool_cant_take_an_answer_meant_for_reap(tmp_path):
    tool = FakeLibrary(tmp_path)
    read, write = os.pipe()
    os.write(write, b"y\n")
    os.close(write)
    kept = os.dup(0)
    os.dup2(read, 0)  # what you typed ahead for "Apply these changes?"
    try:
        ask(library(tool.command), "FAKE1", ["games"], ["nintendo_snes"])
        assert os.read(0, 10) == b"y\n"
    finally:
        os.dup2(kept, 0)
        os.close(kept)
        os.close(read)
    assert tool.calls[0]["stdin"] == ""


def test_a_refusal_is_an_answer_though_it_exits_1(tmp_path):
    tool = FakeLibrary(tmp_path)
    tool.answers(refusal("nas is away", "unreachable"), exit=1)
    assert ask(library(tool.command), "FAKE1", ["games"], ["nintendo_snes"]) == Refusal(True, "nas is away")


@pytest.mark.parametrize("answer, says", [
    ({"stdout": "", "exit": 2, "stderr": "usage: …\ncopy: error: unrecognized arguments: --json\n"},
     r"gave no report \(exit 2: copy: error: unrecognized arguments: --json\)"),
    ({"stdout": "", "exit": 0}, r"gave no report \(exit 0\)"),
    ({"stdout": "12 systems, 40 transfers"}, "something other than its report"),
    ({"stdout": report(serial="OTHER")}, "reported on the device OTHER, and reap asked about FAKE1"),
    ({"stdout": report(games("sony_psp", "psp", GB)), "only": False}, "has games of sony_psp, which reap didn't ask about"),
    ({"stdout": report(files("nintendo_snes", 8)), "only": False}, "has system_files of nintendo_snes, which reap didn't ask about"),
    ({"stdout": report(), "fill": False}, "says nothing of games of nintendo_snes"),  # an empty report is no sign it's all copied
])
def test_an_answer_that_is_no_report_on_what_was_asked(tmp_path, answer, says):
    tool = FakeLibrary(tmp_path)
    tool.answers(**answer)
    with pytest.raises(LibraryError, match=says):
        ask(library(tool.command), "FAKE1", ["games"], ["nintendo_snes"])


def test_a_tool_that_takes_another_set_is_refused(tmp_path, monkeypatch):
    tool = FakeLibrary(tmp_path)
    tool.answers(report(games("nintendo_snes", "snes", GB)))
    picked = library_of({"library": {"command": tool.command}, "systems": {"nintendo_snes": {"library": {"set": "minimal"}}}})
    monkeypatch.setattr("reap.library.tool.arguments", lambda *given: arguments(library(), *given[1:]))  # it doesn't hear of the set
    with pytest.raises(LibraryError, match="takes the set best of nintendo_snes, and systems.nintendo_snes.library.set says minimal"):
        ask(picked, "FAKE1", ["games"], ["nintendo_snes"])


def test_a_tool_that_keeps_another_room_free_is_refused(tmp_path):
    tool = FakeLibrary(tmp_path)  # it keeps 10 GB whatever it's told
    with pytest.raises(LibraryError, match="keeps 10 GB free on card, and library.keep_free says 2.5"):
        ask(library(tool.command, keep_free={"card": 2.5}), "FAKE1", ["games"], ["nintendo_snes"])


def test_a_command_that_isnt_there(tmp_path):
    missing = str(tmp_path / "no-such-tool")
    with pytest.raises(LibraryError, match="can't be started"):
        ask(library(f"'{missing}'"), "FAKE1", ["games"], ["nintendo_snes"])
    assert "can't be started" in starts([missing])


def test_starts_says_why_a_command_fails(tmp_path):
    tool = FakeLibrary(tmp_path)
    assert starts(library(tool.command).command) is None
    assert [call["argv"] for call in tool.calls] == [["--help"]]
    tool.answers("", exit=1, stderr="error: no such project\n")
    assert starts(library(tool.command).command) == "your copy tool doesn't start (exit 1: error: no such project)"
