"""The check of a core's options, as read from its source, against the built core reap installs
(docs/topics/scanning.md#the-check-against-the-built-core).

Which options a core's build declares rests on what a person judged of its build files. An option's key is a text in the
built core, so a key that is or isn't there tests that judgement. It's evidence and no proof: a core may ask RetroArch for
an option it doesn't declare, and the buildbot builds nightly, so its core may be older than the source. Each finding says
what its core shows of that."""

from __future__ import annotations

import datetime
import re
import zlib
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from reap.buildbot.fetch import fetch_core
from reap.buildbot.index import IndexCache
from reap.errors import ReapError, ScanError
from reap.net import Http
from reap.scan.compare import _count
from reap.scan.coreoptions import OptionsReading

ABI = "arm64-v8a"  # every target model's, and the one the Specs judge
_KEY_CHARACTER = re.compile(rb"[\w-]")


@dataclass(frozen=True)
class BuiltCore:
    """A core as the buildbot built it: the build's name, the day, and the file's bytes."""

    build: str
    day: datetime.date
    data: bytes

    def holds(self, key: str) -> bool:
        """Whether a key is a text of its own in the core. C ends a text with a zero byte, so a longer key that starts the
        same isn't it. Before it may be anything but a key's character: numbers can come first, not only another text."""
        text, at = key.encode() + b"\0", -1
        while (at := self.data.find(text, at + 1)) >= 0:
            if not _KEY_CHARACTER.match(self.data[at - 1:at]):
                return True
        return False

    def ends(self, key: str) -> bool:
        """Whether a key ends some text of the core, its own or a longer one's."""
        return key.encode() + b"\0" in self.data


class BuiltCores:
    """The buildbot's cores, each downloaded once and kept under `folder`, reap-scan's own, until the buildbot has a newer one."""

    def __init__(self, http: Http, folder: Path) -> None:
        self._http, self._folder = http, Path(folder)
        self._index = IndexCache(http)
        self._down = ""  # why the index can't be read: asked once, not again for each core of a scan

    def get(self, build: str) -> BuiltCore:
        if self._down:
            raise ScanError(self._down)
        try:
            listed = self._index.build(ABI, build)
        except ReapError as exc:
            self._down = str(exc)
            raise ScanError(self._down) from exc
        if listed is None:
            raise ScanError(f"the buildbot has no {ABI} build {build}")
        crc, written = listed
        try:
            day = datetime.date.fromisoformat(written)
        except ValueError as exc:
            raise ScanError(f"the buildbot's index gives {build} the day {written!r}, which isn't a date") from exc
        try:
            path = fetch_core(self._http, self._folder, ABI, build, crc)
            data = path.read_bytes()
        except (ReapError, OSError) as exc:
            raise ScanError(str(exc)) from exc
        if f"{zlib.crc32(data):08x}" != crc:  # fetch_core checks a download, and takes what the cache holds by its name
            raise ScanError(f"{path} isn't the file the buildbot built: delete it, and scan again")
        return BuiltCore(build, day, data)


@dataclass(frozen=True)
class Checked:
    """What the check found: `problem` stops the scan, and `notes` are for a person to look at."""

    problem: str | None = None
    notes: tuple[str, ...] = ()


def check(read: OptionsReading, core: BuiltCore, commit: str, committed: datetime.datetime, names_commit: bool) -> Checked:
    """Every option the build was judged to declare is looked for in the built core, and every one it was judged not to.
    `commit` is the source's, `committed` when it was made, and `names_commit` the Spec's."""
    problem, notes = None, []
    missing = {
        key: f"{where}, there only as the end of a longer text, as a linker may store it" if core.ends(key) else where
        for key, where in read.where.items() if not core.holds(key)
    }
    if missing:
        what = f"{_count(len(missing), 'option')} not in the built core {core.build} ({core.day}): {_listed(missing.items())}"
        wrong = "a name the Options settles is settled wrong, or the list read isn't the one built"
        if len(missing) == len(read.where) > 1:
            what = f"none of the {len(missing)} options' names is in the built core {core.build} ({core.day}), the first {_listed([next(iter(missing.items()))])}"
            wrong = "the start they share is read wrong, or this isn't the core's build"
        problem = f"{what}. {_lag(core, commit, committed, names_commit, wrong)}"
    unlisted = [(key, where) for key, where in read.left_out.items() if core.holds(key)]
    if unlisted:
        wrong = "the core asks for it by name, and the Options lists it in `by_name` with the line, or a name the Options settles is settled wrong"
        notes.append(
            f"{_count(len(unlisted), 'option')} the build was judged not to declare, and the built core {core.build} ({core.day}) holds the name: {_listed(unlisted)}. "
            f"{_lag(core, commit, committed, names_commit, wrong)}"
        )
    if read.unread:
        notes.append(f"{_count(len(read.unread), 'line')} of the list in a branch the build leaves out with a key that can't be read, so it isn't looked for in the built core: {', '.join(read.unread)}")
    return Checked(problem, tuple(notes))


def _listed(keys: Iterable[tuple[str, str]]) -> str:
    return ", ".join(f"{key} ({where})" for key, where in keys)


def _lag(core: BuiltCore, commit: str, committed: datetime.datetime, names_commit: bool, wrong: str) -> str:
    """Whether the core may be older than the source, and what follows. A core that names the commit it was built from settles it.
    For one that names none, the day it was built is weaker evidence: the index gives no hour, so a day either way counts, and a
    commit can be pushed long after it was made."""
    short, day = commit[:7], committed.date()
    if re.search(rb"(?<![0-9a-f])" + short.encode(), core.data):
        return f"The core holds {short}, the commit read, so it isn't older than the source: {wrong}"
    if names_commit:
        return f"The core doesn't hold {short}, the commit read, and it names the one it was built from, so that was another: scan again once the buildbot has built this one, and if this stays, {wrong}"
    if day < core.day - datetime.timedelta(days=1):
        return f"The core names no commit, and the one read was made on {day}, before the core was built, so unless it was pushed later the core isn't older than the source: {wrong}"
    return f"The core names no commit, and the one read was made on {day}, so the core may be older than the source: scan again once the buildbot has built it, and if this stays, {wrong}"
