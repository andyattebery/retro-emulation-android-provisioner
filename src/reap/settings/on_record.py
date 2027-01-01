"""A value you changed on the device since reap wrote it (docs/topics/writing.md#a-key-you-changed-on-the-device), for the settings step: whether
one is to be written or left (`decide`, which a core's options go by too), and the keys of a file that the app's mapping lists in
`kept_on_device` (`FileKeys`). Which keys of such a file the rule leaves out comes from the stored scan: nothing here names an app."""

from __future__ import annotations

import operator
from collections.abc import Callable, Collection
from dataclasses import replace
from functools import partial

from reap.appdata import Facts, Key, find_key, same_value
from reap.config.paths import alike, volume_of
from reap.settings.files import AppWork, FileWork, KeptFile, KeptKeys, Reads, one_value, reads_as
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


def _volume_in(reads: Reads, path: str) -> bool:
    """Whether the volume a path is on is in the device: a card may be out, and its files aren't gone then."""
    return volume_of(path) == "primary" or reads.exists("/".join(path.split("/")[:3]))


class FileKeys:
    """One file whose keys are left once you changed them on the device, in one run: `doc`, None where it isn't there, and the `records` of the app's such
    files, by path. `missing` are the keys of a frontend's theme, where the one your config names isn't on the device: what is on record of
    them counts for nothing. `held` are keys your config names whose value reap can't work out now, so they stay on record. `unread`: the file is there, and
    reap can't read it, so only what is `missing` comes off."""

    def __init__(
        self, reads: Reads, work: AppWork, place: str, path: str, doc: Document | None, records: dict[str, OptionsRecord],
        held: Collection[tuple[str, ...]] = (), missing: Collection[tuple[str, ...]] = (), unread: bool = False,
    ):
        self.facts: Facts = reads.facts
        self.work, self.there = work, doc is not None
        self.off = {named(key) for key in missing}
        mine = {where: record for where, record in records.items() if record.place == place}
        here = sorted((where for where in mine if alike(where) == alike(path)), key=lambda where: where != path)  # by this very name first
        absent = [where for where in mine if where not in here and not reads.exists(where)]
        at = None
        if self.there or unread:  # its own record, or that of the file it was before it moved
            at = here[0] if here else self._moved(reads, mine, absent)
        gone = [where for where in (absent if self.there or unread else [*absent, *here]) if _volume_in(reads, where)]
        self.record = mine[at] if at is not None else OptionsRecord()
        on_record = {*self.record.values, *self.record.untyped, *self.record.begun}
        self.file = KeptFile(place, path, None if unread else {}, off=tuple(sorted(self.off & on_record)), was=at if at != path else None, gone=tuple(gone),
                             anew=not self.there and not unread)
        if not unread:
            self.file.in_effect.update({named(key): True for key in held if named(key) not in self.off})
        self.moves = {mover.key for each in self.facts.places.values() for mover in each.moved_by if mover.file == place}
        self.before: dict[tuple[str, ...], str | None] = {}

    @staticmethod
    def _moved(reads: Reads, mine: dict[str, OptionsRecord], absent: list[str]) -> str | None:
        """Which file on record the app's is, where it has no record of its own: the last made of those that aren't where they were. One on a card that is
        out may be there still, so it counts only where it is the last of them all."""
        last = max([where for where in absent if _volume_in(reads, where)] or mine, key=lambda where: mine[where].at, default=None)
        return last if last in absent else None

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
        """What came of the file, put with the app's work, and with the `file` to write where there is one."""
        work.kept.append(self.file)
        if file is not None:
            file.kept = KeptKeys(self.before)


def held_to_plan(
    files: list[FileWork], planned: list[FileWork], kept: list[KeptFile], facts: Facts,
) -> tuple[list[FileWork], list[str], list[str]]:
    """`files`, each whose keys are left once you changed them without the keys `plan` didn't list, and without those under the rule that have another
    value on the device than `plan` showed; then what each of the two are, those `plan` listed and reap now leaves among the second. A file `plan` didn't
    list at all is the step's to refuse, and one that is gone since has no key of its to say."""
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
                late += [f"{file.place} {named(change.key)}"] if file.present else []
            elif file.present and not one_value(find_key(facts, file.place, change.key), was.kept.before.get(change.key), file.kept.before.get(change.key)):
                changed.append(f"{file.place} {named(change.key)}")
            else:
                going.append(change)
        if going:
            got.append(replace(file, changes=going))
    return got, late, changed
