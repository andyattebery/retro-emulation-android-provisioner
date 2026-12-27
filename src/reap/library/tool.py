"""The caller of your copy tool (docs/topics/library.md#the-command-reap-runs): the only code that knows its command line. It asks
for a report, with which the tool writes to neither side, or has it copy one kind."""

from __future__ import annotations

import os
import signal
import subprocess
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from time import monotonic

from reap.config.library import Library
from reap.errors import LibraryError
from reap.library import report
from reap.library.report import Refusal, Report, read_report

_KIND = {ours: theirs for theirs, ours in report.KINDS.items()}
_STORAGE = {ours: theirs for theirs, ours in report.STORAGES.items()}
_CTRL_C = 130  # the tool's exit code when Ctrl-C ended it; -SIGINT when that came before it was ready


@dataclass(frozen=True)
class Ended:
    """How a copy ended: the tool's exit code, whether you stopped it with Ctrl-C, and how long it took."""

    code: int
    stopped: bool
    seconds: float


def arguments(
    library: Library, kinds: Sequence[str], systems: Sequence[str], artwork_on: str | None = None, copying: bool = False
) -> list[str]:
    """What follows the command: a report on these kinds for these systems or, `copying`, the copy it is about, with the set you
    picked for a system whose games are asked for. `artwork_on` is the storage artwork goes to."""
    words = ["copy", "android", "/", ",".join(systems), "--adb"]
    if not copying:
        words += ["--rsync-dry-run", "--json"]
    for kind in kinds:
        words += ["--only", _KIND[kind]]
    for system in [each for each in systems if "games" in kinds and each in library.sets]:
        words += ["--rom-variant", f"{system}={library.sets[system]}"]
    for storage, gb in library.keep_free.items():
        words += ["--keep-free-gb", f"{_STORAGE[storage]}={gb}"]
    if artwork_on is not None:
        words += ["--esde-dir", _STORAGE[artwork_on]]
    return words


def _env(serial: str) -> dict[str, str]:
    """The device the tool's adb calls are for: a second one plugged in is never the one it means."""
    return {**os.environ, "ANDROID_SERIAL": serial}


def _not_started(words: Sequence[str], exc: OSError) -> LibraryError:
    return LibraryError(f"your copy tool can't be started: {words[0]}: {exc.strerror or exc}")


def _run(words: Sequence[str], serial: str | None = None) -> subprocess.CompletedProcess:
    """The command run to its end, however long that takes. Its input is empty, so it can't take an answer meant for reap;
    ssh asks for a password on the terminal itself."""
    env = _env(serial) if serial is not None else None
    try:
        return subprocess.run(
            list(words), stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
            check=False,
        )
    except OSError as exc:
        raise _not_started(words, exc) from exc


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
    for each in got.of("games"):
        if (picked := library.sets.get(each.system, each.set)) != each.set:
            raise LibraryError(f"your copy tool takes the set {each.set} of {each.system}, and systems.{each.system}.library.set says {picked}")
    for name, storage in got.storages.items():
        if storage.keep_free != int(library.keep_free[name] * 10**9):
            raise LibraryError(f"your copy tool keeps {storage.keep_free / 10**9:g} GB free on {name}, and library.keep_free says"
                               f" {library.keep_free[name]:g}")
    return got


def copy(
    library: Library, serial: str, kind: str, systems: Sequence[str], artwork_on: str | None = None, lock: int | None = None
) -> Ended:
    """One kind copied to the device adb names `serial`, with the terminal the tool's until it ends: reap reads nothing of what it
    says. `lock` is the open file of the copy's lock, which the tool then holds too.

    Ctrl-C reaches the tool by itself, from the terminal, and reap only takes note and waits for it to end. The handler for that is
    a function, since a signal reap *ignored* would be ignored by the tool as well. Under `ssh -t` the key goes to the library's
    machine and no signal comes here: the exit code then says it."""
    words = [*library.command, *arguments(library, [kind], systems, artwork_on, copying=True)]
    shared = {} if lock is None or os.name == "nt" else {"pass_fds": (lock,)}
    pressed: list[int] = []
    before = signal.signal(signal.SIGINT, lambda number, frame: pressed.append(number))
    began = monotonic()
    try:
        code = subprocess.Popen(words, env=_env(serial), **shared).wait()
    except OSError as exc:
        raise _not_started(words, exc) from exc
    finally:
        signal.signal(signal.SIGINT, signal.SIG_DFL if before is None else before)
    return Ended(code, bool(pressed) or code in (_CTRL_C, -signal.SIGINT), monotonic() - began)


def starts(command: Sequence[str]) -> str | None:
    """Why the command doesn't start, for `reap doctor`; None when it does."""
    try:
        done = _run([*command, "--help"])
    except LibraryError as exc:
        return str(exc)
    return None if done.returncode == 0 else f"your copy tool doesn't start ({_why(done)})"
