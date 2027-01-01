"""What earlier runs left (docs/topics/writing.md#secrets): the originals reap kept before it emptied the secrets in them, and the copies of a
run that was stopped, a theme's among them (reap.settings.theme_copy). `plan` lists them, and `apply` sees to them before the settings step's other work."""

from __future__ import annotations

import os
import posixpath
import re
import shlex
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from reap.appdata import Facts
from reap.device.adb import DeviceLike
from reap.device.staged import STAGED
from reap.errors import DeviceError
from reap.run import Outcome
from reap.settings.files import Reads
from reap.settings.formats import FormatError, without_values

_LEFT = "a copy that a stopped run left"


@dataclass(frozen=True)
class Original:
    """An original that still holds `count` secrets, and the bytes it is to have."""

    app: str
    path: Path
    count: int
    emptied: bytes

    def __str__(self) -> str:
        return f"{self.count} secret{'' if self.count == 1 else 's'} in the original kept of {self.path.name}"


@dataclass(frozen=True)
class Leftovers:
    """What a run found of earlier ones: files of reap's on the `computer`, copies on the `device`, each with its app, and `originals`.
    `notes` name an original reap can't read."""

    computer: list[Path] = field(default_factory=list)
    device: list[tuple[str, str]] = field(default_factory=list)
    originals: list[Original] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        return bool(self.computer or self.device or self.originals)

    def lines(self) -> list[str]:
        """What `plan` prints of them."""
        got = [f"  {'remove':<16} {'reap':<14} {path.name} in var/tmp, {_LEFT}" for path in self.computer]
        got += [f"  {'remove':<16} {app:<14} {posixpath.basename(path)}, {_LEFT}" for app, path in self.device]
        return got + [f"  {'empty':<16} {original.app:<14} {original}" for original in self.originals]


def secrets_of(facts: Facts, place: str) -> set[tuple[str, ...]]:
    """The secret keys a file place can hold: its own, or those of the file whose keys it takes."""
    source = facts.places[place].keys_from
    file = place if source == "own" else source
    return {key.key for key in facts.keys if key.file == file and key.secret}


def without_secrets(facts: Facts, place: str, data: bytes) -> tuple[bytes, int]:
    """A file's bytes with each secret that has a value emptied, and how many that was. FormatError for a file reap can't follow."""
    secret = secrets_of(facts, place)
    return without_values(facts.places[place].format, data, secret) if secret else (data, 0)


def _place_of(facts: Facts, name: str) -> str | None:
    """The file place, of those that can hold a secret, whose file has this name on a device."""
    for place, each in sorted(facts.places.items(), key=lambda item: item[1].scope is not None):  # the app's own files first
        if each.kind != "file" or not secrets_of(facts, place):
            continue
        for alternative in each.at:
            parts = re.split(r"(\{\w+\})", posixpath.basename(alternative.path or place))
            if re.fullmatch("".join(".*" if part.startswith("{") else re.escape(part) for part in parts), name):
                return place
    return None


def to_empty(originals: Path, apps: Mapping[str, tuple[str, Facts]]) -> tuple[list[Original], list[str]]:
    """The originals kept for a device that still hold a secret, and a note for each that reap can't read. `apps` has each package's app
    and its facts."""
    got, notes = [], []
    for package, (app, facts) in apps.items():
        for path in sorted(each for each in (originals / package).rglob("*") if each.is_file()):
            place = _place_of(facts, path.name)
            if place is None:
                continue
            try:
                emptied, count = without_secrets(facts, place, path.read_bytes())
            except (FormatError, OSError) as exc:
                notes.append(f"{app}: reap can't look for a secret in {path}: {getattr(exc, 'strerror', None) or exc}")
                continue
            if count:
                got.append(Original(app, path, count, emptied))
    return got, notes


def left_on_computer(tmp: Path, serial: str) -> list[Path]:
    """The files of reap's own that a killed run left under `var/tmp`: this device's, and those of a reap that kept no folder for each."""
    return sorted(path for path in (*tmp.glob("tmp*"), *(tmp / serial).glob("tmp*")) if path.is_file())


def left_on_device(dev: DeviceLike, reads: Reads) -> list[str]:
    """The copies a stopped run left beside the app's files that can hold a secret: its own, and each file of a core or a folder that is there. One
    that isn't there yet is still to be written, and its copy goes with that."""
    paths = [path for path, name in reads.scoped_files.items() if secrets_of(reads.facts, name)]
    for name, place in reads.facts.places.items():
        if place.kind != "file" or place.scope is not None or not secrets_of(reads.facts, name):
            continue
        if all(alternative.base == "private" for alternative in place.at):
            continue
        if (path := reads.located(name).path) is not None:
            paths.append(path)
    return [f"{path}{STAGED}" for path in paths if dev.exists(f"{path}{STAGED}")]


def clear(dev: DeviceLike, left: Leftovers) -> list[Outcome]:
    """Each leftover removed, and each original emptied (`apply`)."""
    outcomes = []
    for path in left.computer:
        try:
            path.unlink(missing_ok=True)
            outcomes.append(Outcome(True, f"removed {path.name} in var/tmp, {_LEFT}"))
        except OSError as exc:
            outcomes.append(Outcome(False, f"{path}: can't remove {_LEFT}: {exc.strerror}"))
    for original in left.originals:
        new = original.path.with_name(f"{original.path.name}.new")
        try:
            new.write_bytes(original.emptied)
            os.replace(new, original.path)
            outcomes.append(Outcome(True, f"{original.app}: emptied {original}"))
        except OSError as exc:
            outcomes.append(Outcome(False, f"{original.app}: can't empty {original}: {exc.strerror}"))
    for app, path in left.device:
        try:
            dev.shell(f"rm -rf {shlex.quote(path)}")  # a theme's is a folder
            outcomes.append(Outcome(True, f"{app}: removed {posixpath.basename(path)}, {_LEFT}"))
        except DeviceError as exc:
            outcomes.append(Outcome(False, f"{app}: {posixpath.basename(path)}, {_LEFT}: {exc}"))
    return outcomes
