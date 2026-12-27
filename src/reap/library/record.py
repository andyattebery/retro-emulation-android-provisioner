"""What reap keeps of the copies to one device, in two files beside its state.json: the record of what your copy tool last
reported (docs/topics/library.md#what-reap-records), and the lock a copy holds (docs/topics/library.md#a-second-run-beside-the-copy)."""

from __future__ import annotations

import json
import os
from collections.abc import Iterator, Mapping
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from time import sleep
from typing import IO

from reap.errors import LibraryError
from reap.state import now, write_json_atomic

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None
    import msvcrt

_FAR = 1 << 30  # Windows locks bytes, and nobody can read a locked one: so one far behind what the file says


@dataclass(frozen=True)
class Left:
    """How many bytes a report had left to send of a kind, and when that was."""

    bytes: int
    asked: datetime


@dataclass(frozen=True)
class Record:
    """What the last reports said, by kind, and the speed of the last games copy in bytes a second, when there was one."""

    kinds: dict[str, Left] = field(default_factory=dict)
    speed: float | None = None


def load(folder: Path) -> Record:
    """The device's record. One that isn't there or can't be read is empty: it only ever words a line."""
    try:
        data = json.loads((folder / "library.json").read_text(encoding="utf-8"))
        kinds = {kind: Left(int(each["left"]), datetime.fromisoformat(each["asked"]).astimezone()) for kind, each in data["kinds"].items()}
        speed = data["speed"]
        return Record(kinds, float(speed) if speed else None)
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return Record()


def save(folder: Path, left: Mapping[str, int], speed: float | None = None) -> None:
    """What a report just said is left, by kind, over what was on record of the others; and the speed, when a copy gave one. A file
    that can't be written is let be: it only ever words a line, and no reason to lose what a run did."""
    old, asked = load(folder), now()
    kinds = {kind: {"left": each.bytes, "asked": each.asked.isoformat()} for kind, each in old.kinds.items()}
    kinds.update({kind: {"left": count, "asked": asked} for kind, count in left.items()})
    with suppress(OSError):
        write_json_atomic(folder / "library.json", {"kinds": kinds, "speed": round(speed) if speed else old.speed})


def _take(file: IO[str], shared: bool = False) -> bool:
    """The lock on the file, if nobody has it. `shared` is for a look: it stops a copy only while it lasts."""
    try:
        if fcntl is not None:
            fcntl.flock(file, (fcntl.LOCK_SH if shared else fcntl.LOCK_EX) | fcntl.LOCK_NB)
        else:
            os.lseek(file.fileno(), _FAR, os.SEEK_SET)
            msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
    except (BlockingIOError, PermissionError):
        return False
    return True


def _give(file: IO[str]) -> None:
    """The lock let go, for whoever else has the file open through this run: a program the tool left behind can't keep it."""
    if fcntl is not None:
        fcntl.flock(file, fcntl.LOCK_UN)
    else:
        os.lseek(file.fileno(), _FAR, os.SEEK_SET)
        msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)


@contextmanager
def hold(folder: Path) -> Iterator[int | None]:
    """The lock for as long as a copy takes: the number of its open file, which the tool is to have too, or None while another
    run has it. It is the operating system's, so it goes with the last process that has the file open."""
    path = folder / "library.lock"
    try:
        folder.mkdir(parents=True, exist_ok=True)
        file = open(path, "a", encoding="utf-8")
    except OSError as exc:
        raise LibraryError(f"{path} can't be written ({exc.strerror or exc}), and reap copies nothing without it") from exc
    with file:
        try:
            taken = _take(file)
            for _ in range(10):  # a run that only looks, as `holder` does, has it for a moment
                if taken:
                    break
                sleep(0.05)
                taken = _take(file)
        except OSError as exc:
            raise LibraryError(f"{path} can't be locked ({exc.strerror or exc}), and reap copies nothing without it") from exc
        if not taken:
            yield None
            return
        try:
            with suppress(OSError):  # a full disk: what the file says only words a note, and the lock is held without it
                os.ftruncate(file.fileno(), 0)
                os.write(file.fileno(), json.dumps({"pid": os.getpid(), "since": now()}).encode())
            yield file.fileno()
        finally:
            _give(file)


def holder(folder: Path) -> str | None:
    """Who began the copy to the device that is running now, in words; None when none is. That process can be gone, with your copy
    tool going on by itself."""
    try:
        with open(folder / "library.lock", encoding="utf-8") as file:
            if _take(file, shared=True):
                _give(file)
                return None
            file.seek(0)
            said = file.read()
    except OSError:  # no such file; or no lock to be had here, which `hold` then says
        return None
    try:
        data = json.loads(said)
        since = datetime.fromisoformat(data["since"]).astimezone()
        today = since.date() == datetime.now().astimezone().date()
        return f"begun by process {int(data['pid'])} at {since:{'%H:%M' if today else '%Y-%m-%d %H:%M'}}"
    except (ValueError, TypeError, KeyError):
        return "begun by another process"
