"""A core's own options in RetroArch's options files (docs/topics/writing.md#retroarchs-core-options-files), for the settings
step: the core's file, and one for a system that wants another value than its core's file gives it. The app reads one of its options
files and no more, so each carries everything wanted at its level. An option you changed on the device since is left, with a
note. What a system's games then get also says which frame their core draws (`CoreOptions.frame`). Which files
they are comes from the stored scan's places that take their keys from the cores: nothing here names an app."""

from __future__ import annotations

import posixpath
from collections.abc import Callable, Collection
from dataclasses import dataclass, field, replace

from reap.appdata import Apps, Condition, CoreOption, Native, Screen, Setting, StoredCore
from reap.run import DeviceRun
from reap.settings.files import AppWork, FileWork, OptionsFile, Reads, Recorded, shown_name
from reap.settings.formats import Document, parse
from reap.settings.mapped import Wanted, mapped_scales, wanted_options
from reap.settings.on_record import decide
from reap.settings.places import conditions, join_and, switched_off
from reap.settings.rules import scaled
from reap.settings.scoped import LATER, _cores, _listed, _runs, _shares_core_file
from reap.settings.system_files import _own as _in_own_storage
from reap.settings.wanted import KeyChange, Scoped
from reap.state import OptionsRecord

_LISTED = 3  # how many other options files of a core get a note each; more are counted in one


@dataclass(frozen=True)
class _Level:
    """One options file's level: `system`, None for the core's, its `folder` under the ROM folder, `scoped` its file's names,
    `effects`, each option in effect there, and `notes`, what there is to say of the settings that reach one."""

    system: str | None
    folder: str | None
    scoped: Scoped
    effects: dict[str, Wanted]
    notes: tuple[str, ...] = ()

    def wants(self, options: dict[str, CoreOption]) -> list[Wanted]:
        """What it wants of any option at a value you typed, or at another than its default."""
        return [each for name, each in self.effects.items() if each.typed or each.value != options[name].default]


@dataclass(frozen=True)
class _Start:
    """What a new options file starts as: the lines of `doc`, None for none, which are `shown`'s."""

    doc: Document | None = None
    shown: str = ""

    def get(self, name: str) -> str | None:
        return self.doc.get((name,)) if self.doc is not None else None


@dataclass
class _Settled:
    """What a level's options come to in one file: `write` the ones to write, `keep` the value to have on record for each that is as
    wanted, `typed` those of them somebody typed for that file, `gives` what the file has for each once reap is done, and `notes` on
    the ones left."""

    write: dict[str, str] = field(default_factory=dict)
    keep: dict[str, str] = field(default_factory=dict)
    typed: set[str] = field(default_factory=set)
    gives: dict[str, str | None] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)


def _left(what: str, now: str | None, option: CoreOption, wanted: Wanted, typed: bool, record: str | None) -> str:
    """The note on an option reap leaves: `what` is the app, the file and the option, `typed` whether the value is yours for that very
    file; another names where it's from."""
    if wanted.why is not None:
        gives = "reap works out"
    else:
        gives = f"{'your config' if typed else wanted.where} gives" if wanted.yours else "the built-in value is"
    if now is not None and now == option.default and record == wanted.value:
        return (f"{what} is back at its default ({now!r}; {gives} {wanted.value!r}): set on the device, or the installed core doesn't"
                f" take {wanted.value!r}; reap leaves it")
    held = repr(now) if now is not None else "no line for it"
    if record == wanted.value:
        return f"{what} was changed on the device ({held}; {gives} {wanted.value!r}); reap leaves it"
    return f"{what} is {held} on the device ({gives} {wanted.value!r}); reap leaves it"


class _Unread(Exception):
    """An options file that is there and that reap can't read, by its shown name."""


class CoreOptions:
    """One app's options files in one run. `roms` is your ROM folder as `plan` names it, None where it is `none`. `work` holds what they
    come to, until `add_to` puts it with the rest of the app's."""

    def __init__(self, run: DeviceRun, reads: Reads, work: AppWork, roms: str | None):
        self.reads, self.roms = reads, roms
        self.scales: dict[str, dict[str, dict[str, int]]] = {}  # by core, the scale each choice is of an option that multiplies its frame
        self.work = replace(work, files=[], notes=[], problems=[], recorded={}, in_effect={}, right=set(), options_left={})
        self.places = {place.scope: name for name, place in reads.facts.places.items() if place.keys_from == "cores"}
        self.recorded = run.state.options_recorded(work.key, work.first_install_time)
        self.given = {(change.file, change.key): change.value for change in work.raw}  # written before these files are
        self.kept_out: list[str] = []  # the systems that want a value of their own where the app reads no file per folder
        self.waits = False  # whether the app's own files aren't there yet, so none of these is looked at
        self.off: dict[str, tuple[Condition, str]] = {}  # each scope whose files the app doesn't read here: the key that says so, and its value
        self.one_unread = False  # whether the one file for every core is there and can't be read, once a size has asked for it
        self.comes_to: dict[Scoped, dict[str, str | None]] = {}  # what each option in effect comes to at a level, once reap is done

    def _note(self, text: str) -> None:
        self.work.notes.append(f"{self.work.key}: {text}")

    def _path(self, scope: str, scoped: Scoped) -> str | None:
        """Where a level's file is; one reap can't place is that file's problem."""
        path = self.reads.located(self.places[scope], scoped, self.given).path
        if path is None:
            self.work.problems.append(f"{self.work.key}: {self.places[scope]} for {scoped.label()} is nowhere reap can see")
        return path

    def _document(self, scope: str, scoped: Scoped, path: str) -> tuple[Document | None, bool]:
        """A level's file, None where it isn't there, and whether it is there but can't be read, which is its own problem."""
        doc = self.reads.document(self.places[scope], scoped, self.given)
        return doc, shown_name(self.places[scope], path, scoped) in self.reads.problems

    def names(self, level: _Level) -> None:
        """The options the config names for one file on record, the only ones to stay there: every one in effect, or, for a system with no
        file, those set for the system itself."""
        scope = "core" if level.folder is None else "content_folder"
        path = self.reads.located(self.places[scope], level.scoped, self.given).path if scope in self.places else None
        if path not in self.recorded:
            return
        doc, broken = self._document(scope, level.scoped, path)
        there = scope == "core" or doc is not None or broken
        self.work.in_effect[path] = {
            name: self._typed(level, path)(each) for name, each in level.effects.items() if there or each.own
        }

    def _typed(self, level: _Level, path: str) -> Callable[[Wanted], bool]:
        """Whether you typed a value for the file at `path`, a level's: a core's option counts in its system's only where reap made that."""
        made = level.folder is None or self.recorded.get(path, OptionsRecord()).made
        return lambda each: each.typed and (made or each.own)

    def _one_file_path(self) -> tuple[str | None, dict[tuple[str, tuple[str, ...]], str]]:
        """Where the one file for every core is while it's in use, and the values it's in use under."""
        met = {(c.file, c.key): c.is_ for c in conditions(self.reads.ctx, self.places[None])}
        return self.reads.located(self.places[None], None, met).path, met

    def _one_file(self, stored: StoredCore) -> _Start | None:
        """What the app would start a core's first file from: that core's options in its one file for every core, where the
        device has one. None where that is there and can't be read, which is its own problem."""
        place = self.places.get(None)
        if place is None:
            return _Start()
        path, met = self._one_file_path()
        doc = self.reads.document(place, None, met) if path is not None else None
        if place in self.reads.problems:
            return None
        lines = parse(self.reads.facts.places[place].format, b"")
        for name in sorted(stored.options) if doc is not None else []:
            if (value := doc.get((name,))) is not None:
                lines.set((name,), value)
        return _Start(lines, posixpath.basename(path)) if lines.keys() else _Start()

    def _settle(
        self, effects: dict[str, Wanted], options: dict[str, CoreOption], shown: str, held: Callable[[str], str | None],
        record: Callable[[str, bool], str | None], typed: Callable[[Wanted], bool], its_own: bool = True,
    ) -> _Settled:
        """A level's options against one file: what it `held`, and the `record` for an option, by whether you `typed` its value. The file
        isn't the level's own (`its_own`) for a system that goes by its core's."""
        got = _Settled()
        for name, wanted in effects.items():
            option, now, on_record = options[name], held(name), record(name, typed(wanted))
            verdict = decide(now, option.default, wanted.value, typed(wanted), on_record)
            if verdict == "leave":
                now = now if now is not None else option.default
                what = f"{self.work.key}: {shown} {name}"
                got.notes.append(_left(what, now, option, wanted, typed(wanted) and its_own, on_record))
                got.gives[name] = now
                continue
            got.gives[name] = got.keep[name] = wanted.value
            if typed(wanted):
                got.typed.add(name)
            if verdict == "write":
                got.write[name] = wanted.value
        return got

    def _left_alone(self, path: str, settled: _Settled) -> None:
        """What is left as you changed it on the device, of the options of the file at `path`."""
        self.work.notes += settled.notes
        if left := settled.gives.keys() - settled.keep.keys():
            self.work.options_left[path] = left

    def _add(
        self, scope: str, level: _Level, path: str, there: bool, options: dict[str, CoreOption], write: dict[str, str],
        keep: dict[str, str], typed: Collection[str], held: Callable[[str], str | None], start: _Start = _Start(),
        starts_as: str | None = None, its_there: bool = False, new: str = "", made_for: Collection[str] | None = None,
    ) -> None:
        """One file's work: the options to `write`, each with the value `held` now, and what to have on record, of which somebody `typed`
        some; or, where there is nothing to write, what isn't on record yet. `its_there`: the file at `starts_as` is on the
        device. `new` is what `plan` says of a file that isn't there, and `made_for` the options it is made for, where not any of them."""
        place = self.places[scope]
        shown = shown_name(place, path, level.scoped)
        if not write:
            record = self.recorded.get(path, OptionsRecord())
            if keep.keys() >= {name for name, each in level.effects.items() if there or scope == "core" or each.own}:
                self.work.right.add(path)
            # what was right in a file that is gone is recorded anew, and so is a system's once it has a file of its own
            anew = record.there != there and (record.there or scope != "core")
            on_record = {**record.untyped, **record.values}
            record = OptionsRecord() if anew else record

            def missing(name: str, value: str) -> bool:
                if name in record.begun:
                    return True
                if name in typed:
                    return record.values.get(name) != value
                if not there and scope != "core":  # it goes by its core's file, whose record says whose the value there is
                    return False
                # a default nobody typed decides nothing, so it needs no record
                return on_record.get(name, options[name].default) != value or (anew and value != options[name].default)

            unrecorded = {name: value for name, value in keep.items() if missing(name, value)}
            if unrecorded:
                self.work.recorded[path] = Recorded(shown, unrecorded, frozenset(typed), there)
            return
        whys = [[level.effects[name].why if value == level.effects[name].value else None] for name, value in write.items()]
        whys[0].insert(0, new)
        changes = [
            KeyChange(place, (name,), value, level.effects[name].where, scoped=level.scoped, why="; ".join(filter(None, why)) or None)
            for (name, value), why in zip(write.items(), whys)
        ]
        default = {name: options[name].default for name in write}
        lines = start.doc.render() if start.doc is not None else b""

        def counts_as(held: Callable[[str], str | None]) -> dict[str, str | None]:
            return {name: now if (now := held(name)) is not None else default[name] for name in write}

        self.work.files.append(FileWork(
            place, path, self.reads.facts.places[place].format, changes, there, {(name,): held(name) for name in write},
            scoped=level.scoped,
            options=OptionsFile(
                keep, frozenset(typed), before=counts_as(held), read=counts_as(held if there else start.get), default=default,
                made_for=frozenset(write if made_for is None else made_for), start=None if its_there else lines, starts_as=starts_as,
            ),
        ))
        if not there and _in_own_storage(path):
            self._note(f"{shown} will be in {self.work.key}'s own folder under Android/data, where it can't save over a file reap makes:"
                       " an option you change in its menu won't last there")
        for name in write:
            if options[name].open:
                self._note(f"{shown} {name}: reap can't check this value; the core makes its list when it runs")

    def core(self, stored: StoredCore, levels: list[_Level], folders_off: bool) -> None:
        """One core's files: its own, then each of its systems'."""
        first, *systems = levels
        path = self._path("core", first.scoped)
        if path is None:
            return
        doc, broken = self._document("core", first.scoped, path)
        start: _Start | None = _Start(doc, posixpath.basename(path)) if doc is not None else None
        if doc is None and not broken:
            start = self._one_file(stored)
        settled = _Settled()
        reaps: dict[str, str] = {}  # what the core's file has of reap's, for a system's file that starts as it
        if start is not None:
            shown = shown_name(self.places["core"], path, first.scoped) if doc is not None or start.doc is None else start.shown
            record = self.recorded.get(path, OptionsRecord())
            record = record if doc is not None else OptionsRecord()  # a file that isn't there holds nothing of yours
            settled = self._settle(first.effects, stored.options, shown, start.get,
                                   lambda name, typed: record.known(start.get, typed).get(name), self._typed(first, path))
            reaps = {**record.known(start.get, typed=False), **settled.keep}
            self._left_alone(path, settled)
            self.comes_to[first.scoped] = settled.gives
            new = f"starts from {start.shown}" if doc is None and start.doc is not None else ""
            self._add("core", first, path, doc is not None, stored.options, settled.write, settled.keep, settled.typed, start.get, start, new=new)

        def gives(name: str) -> str | None:  # what a system on this core has with no file of its own, once reap is done
            if name in settled.gives:
                return settled.gives[name]
            held = start.get(name)
            return held if held is not None else stored.options[name].default

        ours = {path.casefold()}
        for level in systems if "content_folder" in self.places else []:
            if folders_off:
                if start is not None and self._own(level, stored, gives, settled, reaps, "", {}).write:
                    self.kept_out.append(level.system)
                continue
            own_path = self._path("content_folder", level.scoped)
            if own_path is None:
                continue
            ours.add(own_path.casefold())
            if level.effects:
                self._system(stored, level, own_path, path, start, settled, gives, reaps, cores=doc is not None)
        if not folders_off and any(level.wants(stored.options) for level in levels):
            self._others(path, ours)

    def _own(
        self, level: _Level, stored: StoredCore, gives: Callable[[str], str | None], core: _Settled, reaps: dict[str, str], shown: str,
        known: dict[str, str],
    ) -> _Settled:
        """The values set for a system itself, against what its core's file `gives` it, `known` those on record for the system. One of yours
        that was right there is left once the core's value is changed on the device, and written once your config changes the core's. One
        nobody typed goes over what `reaps` has as reap's in the core's file, never over a choice of yours there."""
        own = {name: each for name, each in level.effects.items() if each.own}

        def record(name: str, typed: bool) -> str | None:
            if not typed:
                return reaps.get(name)
            return known.get(name) if core.keep.get(name) != gives(name) else None

        return self._settle(own, stored.options, shown, gives, record, lambda each: each.typed, its_own=False)

    def _system(
        self, stored: StoredCore, level: _Level, path: str, core_path: str, start: _Start | None, core: _Settled,
        gives: Callable[[str], str | None], reaps: dict[str, str], cores: bool,
    ) -> None:
        """One system's file: as any where it's there; else made where a value set for the system isn't what the core's file `gives`
        it, starting as that file, of whose values `reaps` are reap's. `cores`: the core's file is on the device."""
        doc, broken = self._document("content_folder", level.scoped, path)
        shown = shown_name(self.places["content_folder"], path, level.scoped)
        record = self.recorded.get(path, OptionsRecord())
        if doc is not None:
            has = _Start(doc).get
            settled = self._settle(level.effects, stored.options, shown, has, lambda name, typed: record.known(has, typed).get(name),
                                   self._typed(level, path))
            self._left_alone(path, settled)
            self.comes_to[level.scoped] = settled.gives
            self._add("content_folder", level, path, True, stored.options, settled.write, settled.keep, settled.typed, has)
            return
        if broken or start is None:  # start: the core's own file can't be read, so nothing says what this one starts as
            return
        core_shown = shown_name(self.places["core"], core_path, Scoped(library_name=stored.library_name))
        # what was right with no file of its own is on record so; a file that held it, the system's or its core's, may be gone since
        own = self._own(level, stored, gives, core, reaps, core_shown, record.values if cores and not record.there else {})
        self._left_alone(path, own)
        self.comes_to[level.scoped] = own.gives  # any other option is as its core's file gives it
        if not own.write:
            self._add("content_folder", level, path, False, stored.options, {}, own.keep, own.typed, start.get)
            return
        write, keep = {}, {name: each.value for name, each in level.effects.items()}  # left or not
        for name, each in level.effects.items():
            value = own.gives.get(name, gives(name))
            before = start.get(name)
            is_there = value is None or value == (before if before is not None else stored.options[name].default)
            if name in own.write or not is_there:  # its own over the core's, which may change in this same run
                write[name] = value
        # the copy has the core's other values too, and one of reap's there is still reap's
        keep |= {name: value for name, value in reaps.items() if name not in keep and name in stored.options and gives(name) == value}
        typed = {name for name, each in level.effects.items() if each.typed}
        starts = [f"starts from {start.shown}"] if start.doc is not None else []
        if cores or core.write:  # the core's file is there by the time this one is written
            starts = [f"starts as {posixpath.basename(core_path)}"]
        where = f"{self.roms}/{level.folder}" if self.roms is not None else f"its {level.folder} folder"

        def held(name: str) -> str | None:  # what the file starts with: for a value of its own, as the core's is by then
            return core.write[name] if name in own.write and name in core.write else start.get(name)

        new = "; ".join([*starts, f"for the games directly in {where}"])
        self._add("content_folder", level, path, False, stored.options, write, keep, typed, held, start, core_path, cores, new, own.write)

    def _others(self, path: str, ours: set[str]) -> None:
        """The rest of the core's folder: a game's options file, or a folder's that isn't an enabled system's."""
        listed, notes = _listed(self.reads, self.work.key, posixpath.dirname(path))
        self.work.notes += [note.text for note in notes]
        others = [each for each in listed if each.endswith(posixpath.splitext(path)[1]) and each.casefold() not in ours]
        if len(others) > _LISTED:
            self._note(f"{len(others)} other options files in {posixpath.dirname(path)} are for the games they cover; reap leaves them")
            return
        for other in others:
            self._note(f"{other} is the options file for the games it covers; reap leaves it")

    def frame(self, stored: StoredCore, system: str, scoped: Scoped) -> tuple[Native | None, str | None]:
        """The frame a system's core draws here, None for one with no one size, and why it isn't known, as the end of `the size … isn't
        known`: an option it goes by (`CoreFrame.at`) has another value than it was read at, in the file its games use once reap is
        done. An option whose choices are scales, by the core's mapping, multiplies the frame instead. `scoped` is the system's file.
        The frame is as it was read where these files aren't looked at yet."""
        native, at = stored.native[system].native, stored.native[system].at
        if self.waits:
            return native, None
        try:
            values = {name: self._value(stored, scoped, name) for name in at}
        except _Unread as exc:
            return None, f": reap can't read {exc}"
        changed = {name: value for name, value in values.items() if value != at[name]}
        for name, by in self.scales.get(stored.core, {}).items():
            if name in changed and changed[name] in by:
                scale = by[changed.pop(name)]
                native = scaled(native, scale, by[at[name]]) if native is not None else None
        if changed:
            return None, f" with {join_and([f'{name} at {value!r}' for name, value in changed.items()])}"
        return native, None

    def _value(self, stored: StoredCore, scoped: Scoped, name: str) -> str | None:
        """An option's value for a system's games once reap is done: from the first of the system's file and its core's that the app
        reads here and that is there, else from the one file for every core, else the core's default."""
        core = Scoped(library_name=scoped.library_name)
        levels = [("content_folder", scoped), ("core", core)]
        if scoped == core:  # a system that shares its core's file, which the app still reads as its folder's where cores have none
            levels = [("core", core), ("content_folder", replace(core, content_folder=core.library_name))]
        for scope, each in levels:
            if scope not in self.places or scope in self.off:
                continue
            if name in self.comes_to.get(each, {}):
                return self.comes_to[each][name]
            if (doc := self._there(scope, each)) is not None:
                return self._or_default(stored, name, doc.get((name,)))
        known = set(self.reads.problems)
        if self.one_unread or (start := self._one_file(stored)) is None:
            self.one_unread = True  # it's read once, so the next core would find no file and no problem
            self._not_needed(self.places[None], known)
            raise _Unread(posixpath.basename(self._one_file_path()[0]))
        return self._or_default(stored, name, start.get(name))

    @staticmethod
    def _or_default(stored: StoredCore, name: str, held: str | None) -> str | None:
        return held if held is not None else stored.options[name].default

    def _there(self, scope: str, scoped: Scoped) -> Document | None:
        """A level's file, None where it isn't there: its folder is asked for first, since most cores have none yet."""
        path = self.reads.located(self.places[scope], scoped, self.given).path
        if path is None or not self.reads.exists(posixpath.dirname(path)) or not self.reads.exists(path):
            return None
        known = set(self.reads.problems)
        doc, _broken = self._document(scope, scoped, path)
        if doc is None:
            shown = shown_name(self.places[scope], path, scoped)
            self._not_needed(shown, known)
            raise _Unread(shown)
        return doc

    def _not_needed(self, shown: str, known: set[str]) -> None:
        """A file only a frame's size asks for: one reap can't read is no problem of its work, unless it was `known` as one."""
        if shown not in known:
            self.reads.problems.pop(shown, None)

    def add_to(self, work: AppWork) -> None:
        """What these files come to, put after what is there of the app's work."""
        work.files += self.work.files
        work.notes += self.work.notes
        work.problems += self.work.problems
        work.recorded.update(self.work.recorded)
        work.in_effect.update(self.work.in_effect)
        work.right |= self.work.right
        work.options_left.update(self.work.options_left)


def options_held_to_plan(
    files: list[FileWork], planned: list[FileWork], left: dict[str, set[str]],
) -> tuple[list[FileWork], list[str], list[str]]:
    """`files`, each core options file without the options `plan` didn't list, and without those that have another value on the device than it showed;
    then what each of the two are, those `plan` listed and reap now leaves (`left`) among the second: `held_to_plan` for these files. What is held back
    doesn't go on record either. A file that isn't there isn't made once all it is made for is held back, and one `plan` didn't list at all is the
    step's to refuse."""
    listed = {(file.place, file.scoped): file for file in planned if file.options is not None}
    late = []
    changed = [f"{file.shown} {name}" for file in listed.values() for change in file.changes for name in change.key if name in left.get(file.path, ())]
    got = []
    for file in files:
        was = listed.get((file.place, file.scoped))
        if file.options is None or was is None:
            got.append(file)
            continue
        shown = {change.key for change in was.changes}
        going, held = [], set()
        for change in file.changes:
            (name,) = change.key
            if change.key in shown and not was.options.changed(name, file.options.read[name], change.value):
                going.append(change)
                continue
            (changed if change.key in shown else late).append(f"{file.shown} {name}")
            held.add(name)
        if not held:
            got.append(file)
        elif going and (file.present or file.options.made_for - held):
            got.append(replace(file, changes=going, options=file.options.without(held)))
    return got, late, changed


def _levels(
    apps: Apps, settings: dict[str, Setting], run: DeviceRun, app: str, core: str, stored: StoredCore, systems: list[str], screen: Screen | None,
) -> list[_Level]:
    """A core's level, then each of its systems' that has a folder. A system whose folder has the core's own name shares the
    core's file, which then holds the system's values."""
    folders, library = apps.folders(), stored.library_name
    known = [system for system in systems if system in folders]
    shares = _shares_core_file(known, folders, library)

    def level(system: str | None, folder: str | None = None) -> _Level:
        effects, notes = wanted_options(apps, run.resolved, settings, app, core, stored, system, screen)
        return _Level(system, folder, Scoped(library_name=library, content_folder=folder), effects, tuple(notes))

    return [level(shares), *(level(system, folders[system]) for system in known if system != shares)]


def core_options(
    apps: Apps, settings: dict[str, Setting], run: DeviceRun, reads: Reads, work: AppWork, missing: bool, roms: str | None,
    screen: Screen | None,
) -> CoreOptions:
    """The app's options files (docs/topics/writing.md#retroarchs-core-options-files). `missing`: one of the app's own files isn't
    there yet, so none of these is made. `screen` is what a rule works a value out for."""
    options = CoreOptions(run, reads, work, roms)
    work = options.work
    core_place = options.places.get("core")
    if core_place is None:
        return options
    systems = _runs(run.values, work.key)
    known: list[tuple[StoredCore, list[_Level]]] = []
    for core in _cores(systems):
        stored = apps.core(core)
        if stored is None or stored.options is None:  # one the config can name no option of
            continue
        on_core = [system for system, spec in systems if spec.get("core") == core]
        levels = _levels(apps, settings, run, work.key, core, stored, on_core, screen)
        options.scales[core] = mapped_scales(apps.core_mapping(core), settings)
        known.append((stored, levels))
        for level in levels:
            label = f"cores.{core}" if level.folder is None else f"systems.{level.system}"
            work.notes += [f"{work.key} ({label}) {note}" for note in level.notes if level.folder is None or note not in levels[0].notes]
    wanted = [(stored, levels) for stored, levels in known if any(level.effects for level in levels)]
    if missing or any(reads.document(condition.file) is None for condition in conditions(reads.ctx, core_place)):
        options.waits = True
        if any(each.value != stored.options[name].default for stored, levels in wanted for level in levels
               for name, each in level.effects.items()):
            work.notes.append(f"{work.key}: {LATER}")
        return options
    for scope in ("core", "content_folder"):
        if scope in options.places and (switch := switched_off(reads.ctx, options.places[scope], options.given)) is not None:
            options.off[scope] = switch
    unwritten = [level.system if each.own else stored.core for stored, levels in wanted for level in levels for each in level.wants(stored.options)]
    if "core" in options.off and wanted:
        if not unwritten:
            return options
        condition, value = options.off["core"]
        work.notes.append(f"{work.key}: {'/'.join(condition.key)} is {value}, so the options for {join_and(list(dict.fromkeys(unwritten)))} aren't written:"
                          " reap doesn't write the one file that then holds every core's")
        return options
    folders_off = "content_folder" in options.off
    for _stored, levels in known:
        for level in levels:
            options.names(level)
    for stored, levels in wanted:
        options.core(stored, levels, folders_off)
    if options.kept_out:
        condition, value = options.off["content_folder"]
        work.notes.append(f"{work.key}: {'/'.join(condition.key)} is {value}, so {join_and(options.kept_out)} can't have options of"
                          f" {'its' if len(options.kept_out) == 1 else 'their'} own: the core's apply")
    return options
