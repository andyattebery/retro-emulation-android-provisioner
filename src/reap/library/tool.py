"""The caller of your copy tool (docs/topics/library.md#the-command-reap-runs): the only code that knows its command line. It
only ever asks for a report: the tool then writes to neither side."""

from __future__ import annotations

import os
import subprocess
from collections.abc import Collection, Sequence

from reap.config.library import Library
from reap.errors import LibraryError
from reap.library import report
from reap.library.report import Refusal, Report, read_report

_KIND = {ours: theirs for theirs, ours in report.KINDS.items()}
_STORAGE = {ours: theirs for theirs, ours in report.STORAGES.items()}


def arguments(library: Library, kinds: Sequence[str], systems: Sequence[str], artwork_on: str | None = None) -> list[str]:
    """What follows the command: a report on these kinds for these systems. `artwork_on` is the storage artwork goes to."""
    words = ["copy", "android", "/", ",".join(systems), "--adb", "--rsync-dry-run", "--json"]
    for kind in kinds:
        words += ["--only", _KIND[kind]]
    for storage, gb in library.keep_free.items():
        words += ["--keep-free-gb", f"{_STORAGE[storage]}={gb}"]
    if artwork_on is not None:
        words += ["--esde-dir", _STORAGE[artwork_on]]
    return words


def _run(words: Sequence[str], serial: str | None = None) -> subprocess.CompletedProcess:
    """The command run to its end, however long that takes. Its input is empty, so it can't take an answer meant for reap;
    ssh asks for a password on the terminal itself."""
    env = {**os.environ, "ANDROID_SERIAL": serial} if serial is not None else None
    try:
        return subprocess.run(
            list(words), stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
            check=False,
        )
    except OSError as exc:
        raise LibraryError(f"your copy tool can't be started: {words[0]}: {exc.strerror or exc}") from exc


def _why(done: subprocess.CompletedProcess) -> str:
    """How a command ended, with the last line it wrote for a person."""
    said = done.stderr.strip().splitlines()
    return f"exit {done.returncode}" + (f": {said[-1].strip()}" if said else "")


def ask(
    library: Library, serial: str, kinds: Collection[str], systems: Collection[str], artwork_on: str | None = None
) -> Report | Refusal:
    """What a copy of these kinds for these systems would do to the device adb names `serial`, or why the tool won't say. A
    LibraryError for a command that doesn't start, or whose answer isn't a report on what was asked."""
    done = _run([*library.command, *arguments(library, list(kinds), list(systems), artwork_on)], serial)
    if not done.stdout.strip():
        raise LibraryError(f"your copy tool gave no report ({_why(done)})")
    got = read_report(done.stdout)
    if isinstance(got, Refusal):
        return got
    if got.serial != serial:
        raise LibraryError(f"your copy tool reported on the device {got.serial}, and reap asked about {serial}")
    for each in (*got.transfers, *got.not_copied):
        if each.system not in systems or each.kind not in kinds:
            raise LibraryError(f"your copy tool's report has {each.kind} of {each.system}, which reap didn't ask about")
    answered = {(each.kind, each.system) for each in (*got.transfers, *got.not_copied)}
    if silent := [f"{kind} of {system}" for kind in kinds for system in systems if (kind, system) not in answered]:
        raise LibraryError(f"your copy tool's report says nothing of {silent[0]}")  # no sign that they are copied
    for name, storage in got.storages.items():
        if storage.keep_free != int(library.keep_free[name] * 10**9):
            raise LibraryError(f"your copy tool keeps {storage.keep_free / 10**9:g} GB free on {name}, and library.keep_free says"
                               f" {library.keep_free[name]:g}")
    return got


def starts(command: Sequence[str]) -> str | None:
    """Why the command doesn't start, for `reap doctor`; None when it does."""
    try:
        done = _run([*command, "--help"])
    except LibraryError as exc:
        return str(exc)
    return None if done.returncode == 0 else f"your copy tool doesn't start ({_why(done)})"
