"""A value you changed on the device since reap wrote it (docs/topics/writing.md#a-key-you-changed-on-the-device), for the settings step: whether
one is to be written or left (`decide`, which a core's options go by too), and the keys of a file that the app's mapping lists in
`kept_on_device` (`FileKeys`). Which keys of such a file the rule leaves out comes from the stored scan: nothing here names an app."""

from __future__ import annotations

import operator
from collections.abc import Callable, Collection
from dataclasses import replace
from functools import partial

from reap.appdata import Facts, Key, same_value
from reap.config.paths import alike, volume_of
from reap.settings.files import AppWork, FileWork, KeptFile, KeptKeys, Reads, reads_as
from reap.settings.formats import Document
from reap.settings.wanted import KeyChange
from reap.state import OptionsRecord


def decide(
    held: str | None, default: str | None, wanted: str, typed: bool, record: str | None, same: Callable[[str, str], bool] = operator.eq,
) -> str:
    """Whether a value is `right`, or reap is to `write` it or `leave` it: the two tables of docs/topics/writing.md, for a core's options
    (#retroarchs-core-options-files) and for a file's keys (#a-key-you-changed-on-the-device). `held` is the file's value, None where it has no line
    for it; `typed` whether you typed the wanted value; `record` the value reap last wrote or found right there; `same` whether two texts are one
    value to the app."""

    def one(a: str | None, b: str | None) -> bool:
        return a == b or (a is not None and b is not None and same(a, b))

    now = held if held is not None else default
    if one(now, wanted):
        return "right"
    if typed:
        return "leave" if one(record, wanted) else "write"
    if record is None:
        return "write" if one(now, default) else "leave"
    return "write" if one(now, record) else "leave"


def named(key: tuple[str, ...]) -> str:
    """A key path as the record and `plan` have it."""
    return "/".join(key)


def _by(change: KeyChange) -> str:
    """Where a wanted value is from, as the end of a note's second half."""
    if change.yours:
        return "in your config"
    return "as reap works it out" if change.why is not None else "as reap's built-in value"


class FileKeys:
    """One file whose keys are left once you changed them on the device, in one run: `doc`, None where it isn't there, and the `record` of it,
    if any. `missing` are the keys of a frontend's theme, where the one your config names isn't on the device: what is on record of
    them counts for nothing. `held` are keys your config names whose value reap can't work out now, so they stay on record."""

    def __init__(
        self, reads: Reads, work: AppWork, place: str, path: str, doc: Document | None, record: OptionsRecord | None,
        held: Collection[tuple[str, ...]] = (), missing: Collection[tuple[str, ...]] = (),
    ):
        self.facts: Facts = reads.facts
        self.work, self.there = work, doc is not None
        self.off = {named(key) for key in missing}
        self.away = record is not None and self._away(reads, path, doc, record)
        gone = record is not None and not self.away and self._gone(reads, path, doc, record)
        self.record = record if record is not None and not gone and not self.away else OptionsRecord()
        on_record = {*self.record.values, *self.record.untyped, *self.record.begun}
        self.file = KeptFile(place, path, gone=gone, off=tuple(sorted(self.off & on_record)))
        self.file.in_effect.update({named(key): True for key in held if named(key) not in self.off})
        self.moves = {mover.key for each in self.facts.places.values() for mover in each.moved_by if mover.file == place}
        self.before: dict[tuple[str, ...], str | None] = {}

    @staticmethod
    def _gone(reads: Reads, path: str, doc: Document | None, record: OptionsRecord) -> bool:
        """Whether the file on record is gone, or is another than the app's now: the app has made one elsewhere, and the old one is still
        there. One that moved is the same file."""
        return doc is None or (alike(record.path) != alike(path) and reads.exists(record.path))

    @staticmethod
    def _away(reads: Reads, path: str, doc: Document | None, record: OptionsRecord) -> bool:
        """Whether the file on record is on a card that is out. One reap finds elsewhere meanwhile isn't the app's while the app still holds the
        card's folder by a pick."""
        if volume_of(record.path) == "primary" or reads.exists("/".join(record.path.split("/")[:3])):
            return False
        held = any(f"{alike(record.path)}/".startswith(f"{alike(grant)}/") for grant in reads.ctx.grants)
        return doc is None or (alike(record.path) != alike(path) and held)

    def covers(self, stored: Key | None) -> bool:
        """Whether a key goes by the rule: no secret, none that moves a folder, and none the app never saves."""
        return stored is not None and not stored.secret and stored.saved and stored.key not in self.moves

    def to_write(self, change: KeyChange, stored: Key, held: str | None) -> bool:
        """Whether reap is to write a key, of which the file has the value `held`. One that is right and not on record so, or left, is noted
        for what comes of the file."""
        name, same = named(change.key), partial(same_value, stored)
        default = reads_as(None, stored, self.work.mapping.unbound)
        now = held if held is not None else default
        self.file.in_effect[name] = change.yours
        if self.there:
            record = self.record if name not in self.off else OptionsRecord()
            on_record = record.known(lambda each: now if each == name else None, change.yours, same).get(name)
            verdict = decide(held, default, change.value, change.yours, on_record, same)
            if verdict == "right" and self._unrecorded(name, change, default, record, same):
                self.file.right[name] = change.value
            if verdict == "leave":
                self.file.left.add(name)
                has = f"is {now!r} on the device and" if now is not None else "has no line on the device and is"
                self.work.notes.append(f"{self.work.key}: {self.file.place} {name} {has} {change.value!r} {_by(change)}; left as set on the device")
            if verdict != "write":
                return False
        self.before[change.key] = now
        return True

    @staticmethod
    def _unrecorded(name: str, change: KeyChange, default: str | None, record: OptionsRecord, same: Callable[[str, str], bool]) -> bool:
        """Whether a key that is as wanted is still to go on record. A default nobody typed decides nothing, so it needs no record."""
        if name in record.begun:
            return True
        on_record = record.values.get(name) if change.yours else {**record.untyped, **record.values}.get(name, default)
        return on_record is None or not same(on_record, change.value)

    def add_to(self, work: AppWork, file: FileWork | None) -> None:
        """What came of the file, put with the app's work, and with the `file` to write where there is one. The record of a file on a card that is out is
        left as it is."""
        if not self.away:
            work.kept.append(self.file)
        if file is not None:
            file.kept = KeptKeys(self.before, recorded=not self.away)


def held_to_plan(files: list[FileWork], planned: list[FileWork], kept: list[KeptFile]) -> tuple[list[FileWork], list[str], list[str]]:
    """`files`, each whose keys are left once you changed them without the keys `plan` didn't list, and without those under the rule that have another
    value on the device than `plan` showed; then what each of the two are, those `plan` listed and reap now leaves among the second. A file `plan` didn't
    list at all is the step's to refuse."""
    listed = {(file.place, change.key): file for file in planned if file.kept is not None for change in file.changes}
    places = {file.place for file in planned}
    late, changed = [], [
        f"{place} {named(key)}" for place, key in listed if any(each.place == place and named(key) in each.left for each in kept)
    ]
    got = []
    for file in files:
        if file.kept is None or file.place not in places:
            got.append(file)
            continue
        going = []
        for change in file.changes:
            was = listed.get((file.place, change.key))
            if was is None:
                late.append(f"{file.place} {named(change.key)}")
            elif was.kept.before.get(change.key) != file.kept.before.get(change.key):
                changed.append(f"{file.place} {named(change.key)}")
            else:
                going.append(change)
        if going:
            got.append(replace(file, changes=going))
    return got, late, changed
