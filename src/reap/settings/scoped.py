"""An app's files with one per scope value (docs/topics/writing.md#es-de-and-retroarchs-cores), for the settings step:
a frontend's emulator for each enabled system (`_frontend`), and the cores' and systems' settings in a layered stack
(`_layered`). `_scoped` gives the app's changes in all of them."""

from __future__ import annotations

import posixpath
from collections.abc import Callable, Collection
from dataclasses import dataclass, replace

from reap.appdata import NO_SHADER, Apps, Arrangement, Facts, Mapping, Native, Screen, Setting, StoredCore, find_key
from reap.config.resolve import Resolved
from reap.config.settings import InEffect, effective
from reap.errors import DeviceError
from reap.run import DeviceRun
from reap.settings.files import AppWork, Reads, _listing, same, shown_name
from reap.settings.formats import FormatError, parse
from reap.settings.places import Located, _alike, _plain, join_and, switched_off, within
from reap.settings.rules import Fit
from reap.settings.shaders import Looks
from reap.settings.wanted import (
    Instruction, KeyChange, Note, Scoped, app_wanted, frontend_changes, rescope, your_folder,
)

Drawn = Callable[[StoredCore, str, Scoped], tuple[Native | None, str | None]]  # reap.settings.options.CoreOptions.frame

# A core's and a system's files in a layered stack (writing.md#es-de-and-retroarchs-cores): which ones, from the config
# and the facts alone, with no device call.


def _written(mapping: Mapping) -> set[str]:
    """The files the mapping writes: its file routes' and its binds'."""
    files = {route.file for route in mapping.settings.values() if route.route == "file"}
    return files | ({mapping.binds.file} if mapping.binds is not None and mapping.binds.route == "file" else set())


def _stacked(facts: Facts, scope: str, written: set[str]) -> str | None:
    """The app's layered (`stack`) place of `scope` that takes its keys from a file the mapping writes; None when it
    has none."""
    return next(
        (
            name for name, place in facts.places.items()
            if place.scope == scope and place.layering == "stack" and place.keys_from in written
        ),
        None,
    )


def _enabled(values: dict) -> list[tuple[str, dict]]:
    """The enabled systems, each with its config entry, in the config's order."""
    return [(system, spec) for system, spec in values["systems"].items() if spec.get("enabled")]


def _runs(values: dict, app: str) -> list[tuple[str, dict]]:
    """The enabled systems `app` runs, each with its config entry, in the config's order."""
    return [(system, spec) for system, spec in _enabled(values) if spec.get("emulator") == app]


def _system_folders(values: dict, table: dict[str, str], app: str, root: str) -> dict[str, str]:
    """The enabled systems `app` runs, in the config's order, each with its folder under `root`: the one the folder
    table (`Apps.folders`) names. A system the table has no folder for is left out."""
    return {system: f"{root}/{table[system]}" for system, _spec in _runs(values, app) if system in table}


def _rom_folders(
    values: dict, effects: dict[str, InEffect], table: dict[str, str], app: str, storage: str
) -> dict[str, str]:
    """The folder `app` is asked for as its ROM folder, for each enabled system it runs, where it takes the folder by a
    pick or by hand (docs/topics/writing.md#the-rom-folder-an-app-is-asked-for). Empty where `folders.roms` itself is
    the one: for an app that runs no system, and where the config sets `folders.roms` for the app. Empty too where that is
    `none`."""
    roms = effects["folders.roms"]
    root = your_folder(storage, roms.value)
    if root is None or roms.where == f"apps.{app}.settings":
        return {}
    return _system_folders(values, table, app, root)


def _known_rom_folders(
    resolved: Resolved, settings: dict[str, Setting], table: dict[str, str], app: str, storage: str
) -> dict[str, str]:
    """The ROM folders reap knows by name, for a pick to say which of them `app` has instead
    (docs/topics/writing.md#the-rom-folder-an-app-is-asked-for): the one every app goes by and each system's in it, then the
    app's own and each system's in that. Each is as `_alike` gives it, so it's there once, with the name `plan` shows: its path
    on `device.storage`, or its whole path where it isn't on it. One set to `none` is left out."""
    got: dict[str, str] = {}
    for each in (None, app):
        root = your_folder(storage, effective(resolved, settings, app=each)["folders.roms"].value)
        if root is not None:
            for folder in (root, *(f"{root}/{name}" for name in table.values())):
                got.setdefault(_alike(folder), _plain(folder).removeprefix(f"{_plain(storage)}/"))
    return got


def _system_file_folders(values: dict, app: str, root: str) -> dict[str, str]:
    """The folder each enabled system `app` runs has your system files in, under `root` (`folders.system_files`): named
    by the system's id, as copy-library names it (docs/topics/writing.md#system-files)."""
    return _system_folders(values, {system: system for system in values["systems"]}, app, root)


def _cores(systems: list[tuple[str, dict]]) -> list[str]:
    """The cores these systems run on, each once, sorted."""
    return sorted({spec["core"] for _system, spec in systems if spec.get("core")})


def _below(changes: list, source: str) -> dict[tuple[str, tuple[str, ...]], str]:
    """Each wanted value in `source`, an unscoped own-keys file, by `(file, key)`: what a key that a file layered on it
    doesn't hold compares as (`rescope`'s `below`). A key move isn't one: folders are the app's, not a core's."""
    return {
        (change.file, change.key): change.value for change in changes
        if isinstance(change, KeyChange) and change.file == source and change.scoped is None and change.folder is None
    }


def _sets(effects: dict[str, InEffect], where: str) -> bool:
    """Whether any setting in `effects` (effective's) takes a value of yours from `where`, such as
    `cores.snes9x.settings`. A built-in value there, as a system's built-in look is, isn't something you set."""
    return any(each.where == where and each.yours for each in effects.values())


def _no_folder_notes(resolved: Resolved, settings: dict[str, Setting], app: str) -> list[Note]:
    """For an app with no file per content folder, a note for each enabled system it runs whose own settings the
    config sets: those settings don't reach it (docs/topics/settings.md#overrides-for-one-app-core-or-system)."""
    def asked(system: str) -> dict[str, InEffect]:
        """The system's values, less a shader of `none`: an app with no file per folder has none already."""
        effects = effective(resolved, settings, app=app, system=system)
        return {name: each for name, each in effects.items() if not (settings[name].type == "shader" and each.value == NO_SHADER)}

    return [
        Note(f"{app}: has no file per folder, so systems.{system}.settings don't apply to it")
        for system, _spec in _runs(resolved.values, app)
        if _sets(asked(system), f"systems.{system}.settings")
    ]


def _no_folder_known(app: str, system: str) -> Note:
    """The folder table has no folder for a system, so reap can't name the system's file."""
    return Note(f"{app}: no folder known for {system}; reap-scan folders import")


def _with_settings(
    resolved: Resolved, settings: dict[str, Setting], app: str, core: str, systems: list[tuple[str, dict]]
) -> bool:
    """Whether the config sets the core's own settings, or one of its systems'."""
    return _sets(effective(resolved, settings, app=app, core=core), f"cores.{core}.settings") or any(
        _sets(effective(resolved, settings, app=app, core=core, system=system), f"systems.{system}.settings")
        for system, _spec in systems
    )


def _frame(stored: StoredCore, core: str, system: str, screen: Screen, scoped: Scoped, drawn: Drawn) -> Fit:
    """What the rules go by for one system: the frame its core draws it at, which `drawn` gives, or why it isn't known: an option it
    goes by has another value than it was read at. A pair reap's facts have no entry for wasn't read, which isn't the same as
    a system with no one size."""
    if system not in stored.native:
        return Fit(screen, missing=f"the size {core} draws {system} at isn't known")
    native, why = drawn(stored, system, scoped)
    if why is not None:
        return Fit(screen, missing=f"the size {core} draws {system} at isn't known{why}")
    return Fit(screen, native, per_game=native is None)


@dataclass(frozen=True)
class _Level:
    """What reap wants in one core's or one system's file: `name`, the core or the system, `label` it goes by in a note,
    `scoped` its file's names, `changes` what `app_wanted` gives for its values, and `below`, what each key compares as
    where the file doesn't hold it: the wanted value of the file below. `look` is the level's look in effect, for an
    app whose mapping has a shader block."""

    name: str
    label: str
    scoped: Scoped
    changes: list[KeyChange | Instruction | Note]
    below: dict[tuple[str, tuple[str, ...]], str]
    look: InEffect | None = None

    def differs(self, source: str, holds: Callable[[tuple[str, ...], str], bool]) -> bool:
        """Whether any value wanted here, among the keys of `source`, isn't what applies without the file: the value
        wanted in the file below, or, for a key reap wants no value for there, the one it `holds`."""
        return any(
            self.below[ref] != value if ref in self.below else not holds(ref[1], value)
            for ref, value in _below(self.changes, source).items()
        )


def _level_notes(app: str, level: str, items: list, below: set[str]) -> list[Note]:
    """The notes `app_wanted` gave for a core's or a system's values (`level`, such as `cores.snes9x`) that the level
    below didn't (`below`, its note texts), named by the level: `retroarch (cores.snes9x) hotkeys.menu: …`. Each
    starts with the app's key, as every app_wanted note does."""
    return [
        Note(f"{app} ({level}){item.text.removeprefix(app)}")
        for item in items if isinstance(item, Note) and item.text not in below
    ]


def _shares_core_file(systems: list[str], folders: dict[str, str], library: str) -> str | None:
    """The system whose folder is named as its core's own is, but for case: the two names are one file where storage ignores case."""
    return next((system for system in systems if folders[system].casefold() == library.casefold()), None)


LATER = "its own files aren't there yet; its per-core and per-system files follow on a later run"

# The work, with the device.


def _own_missing(reads: Reads, wanted: list[KeyChange | Instruction | Note], pending: dict[str, str]) -> bool:
    """Whether a file of the app's own that its `wanted` changes are in isn't there yet, or can't be read; one inside a `pending` place
    isn't asked for."""
    own = {item.file for item in wanted if isinstance(item, KeyChange) and item.scoped is None}
    own = {file for file in own if not any(within(reads.facts, file, place) for place in pending)}
    return any(reads.document(file) is None for file in own)


def _scoped(
    apps: Apps, settings: dict[str, Setting], run: DeviceRun, reads: Reads, work: AppWork,
    wanted: list[KeyChange | Instruction | Note], arrangement: Arrangement | None, storage: str, screen: Screen | None,
    pending: dict[str, str], drawn: Drawn, reach: Collection[str], looks: Looks | None = None,
) -> list[KeyChange | Note]:
    """The app's changes in the files of its scoped places, one file per scope value
    (docs/topics/writing.md#es-de-and-retroarchs-cores): a frontend's emulator for each enabled system, and the
    cores' and systems' settings in a layered stack. `wanted` is the app's own changes. While a file those are in
    isn't there yet, none: a scoped file is created only once the app's first run has made its own files. Then a
    change that would be written (one whose value differs from what applies without the file) gives one note in
    place of the work, its notes included; with none such, the work's notes stand alone. An own file inside a
    `pending` place isn't asked for: it's neither read nor written until you pick it. `drawn` gives the frame a system's
    core draws at the options its games get (reap.settings.options), and `reach` holds the settings that reach a core as an option. `looks` is the app's looks, for
    one whose mapping has a shader block: each level's switch goes into that level's changes, and its presets are
    gathered there (reap.settings.shaders)."""
    key, mapping = work.key, work.mapping
    missing = _own_missing(reads, wanted, pending)  # read first: then no scoped folder is looked at
    got: list[KeyChange | Note] = []
    if mapping.emulator is not None:
        got += _frontend(apps, run, key, mapping)
    got += _layered(apps, settings, run, reads, work, wanted, arrangement, storage, screen, drawn, reach, look=not missing, looks=looks)
    if not missing:
        return got
    shaders = looks is not None and looks.wants()
    if looks is not None:
        looks.drop()
    if shaders or any(isinstance(item, KeyChange) and (item.below is None or item.value != item.below) for item in got):
        return [Note(f"{key}: {LATER}")]
    return [item for item in got if not isinstance(item, KeyChange)]


def _layered(
    apps: Apps, settings: dict[str, Setting], run: DeviceRun, reads: Reads, work: AppWork,
    wanted: list[KeyChange | Instruction | Note], arrangement: Arrangement | None, storage: str, screen: Screen | None,
    drawn: Drawn, reach: Collection[str], look: bool, looks: Looks | None = None,
) -> list[KeyChange | Note]:
    """The cores' and systems' settings in a layered stack: for each core of the enabled systems the app runs, the
    file of its `core` place, then each of its systems' files of the `content_folder` place, both the `stack` places
    that take their keys from a file the mapping writes (RetroArch's overrides, over retroarch.cfg). A core with no
    stored facts is a note when the config sets its settings or one of its systems'. While a key switches the
    core's files off, none are written, and one note for the app names the cores and systems whose settings won't
    take effect: those that want a value the file below doesn't give them. A system with settings on an app with no such file per folder is a note. Without `look` (the
    app's own files aren't there yet, so nothing scoped is written), no core's folder is listed, and none of its
    files read."""
    key, facts = work.key, reads.facts
    written = _written(work.mapping)
    systems = _runs(run.values, key)
    core_place, folder_place = _stacked(facts, "core", written), _stacked(facts, "content_folder", written)
    got: list[KeyChange | Note] = []
    if folder_place is None:
        got += _no_folder_notes(run.resolved, settings, key)
    if core_place is None:
        return got
    off = switched_off(reads.ctx, core_place)  # the key the place waits on, with its value here, when it's off
    unused: list[str] = []  # the cores and systems whose settings won't take effect while it is
    for core in _cores(systems):
        stored = apps.core(core)
        on_core = [(system, spec) for system, spec in systems if spec.get("core") == core]
        if stored is None:
            if _with_settings(run.resolved, settings, key, core, on_core):  # only what the config sets is lost
                got.append(Note(f"{key}: no facts for core {core}; its settings aren't written"))
            continue
        source = facts.places[core_place].keys_from
        levels, no_folder = _levels(apps, settings, run, work, core, stored, on_core, folder_place is not None,
                                    _below(wanted, source), arrangement, storage, screen, drawn, reach)
        located = reads.located(core_place, Scoped(library_name=stored.library_name))
        if located.path is None and located.how == "unknown" and off is not None:
            def holds(key_path: tuple[str, ...], value: str) -> bool:  # none of these files is read: the app's own is what applies
                return _is(reads, work.mapping, source, key_path, reads.read_key(source, key_path), value)

            unused += [
                level.name for index, level in enumerate(levels)
                if level.differs(source, holds) or (looks is not None and _own_look(looks, levels, index))
            ]
            continue
        folder = posixpath.dirname(located.path) if look and located.path is not None else None
        listed, notes = _listed(reads, key, folder)
        if looks is not None and look:
            _looks(reads, looks, levels, core_place, folder_place, source, listed)
        elif looks is not None and any(level.look is not None for level in levels):
            looks.pending = True
        got += notes + no_folder
        got += _core_files(reads, key, located, listed, levels, core_place, folder_place, wanted, work.mapping, work.raw)
    if unused:
        condition, value = off
        got.append(Note(f"{key}: {'/'.join(condition.key)} is {value}, so the settings for {join_and(unused)} won't"
                        " take effect"))
    return got


def _is(reads: Reads, mapping: Mapping, source: str, key: tuple[str, ...], held: str | None, wanted: str) -> bool:
    """Whether a key of `source` that a file holds as `held` (None: it doesn't) is what's `wanted` already."""
    return same(held, wanted, find_key(reads.facts, source, key), mapping.unbound)


def _own_look(looks: Looks, levels: list[_Level], index: int) -> bool:
    """Whether a level has a look of yours that isn't the look of the level below it: what its switch would carry."""
    look, below = levels[index].look, looks.app_look if index == 0 else levels[0].look
    return look is not None and look.yours and look.value != (below.value if below is not None else None)


def _looks(
    reads: Reads, looks: Looks, levels: list[_Level], core_place: str, folder_place: str | None, source: str,
    listed: list[str],
) -> None:
    """One core's looks (docs/topics/writing.md#retroarchs-shader-presets): for the core's level, then each of its
    systems', the switch added to the level's changes, so it goes into that level's file as any key does, and the
    level's preset decided. A condition on the preset's place is judged by what reap wants in the level's file, else
    what the device holds there: the level's own file, the core's, then the app's."""
    there = {path.casefold() for path in listed}
    looks.in_folder(listed)

    def held(index: int) -> Callable[[tuple[str, tuple[str, ...]]], str | None]:
        own = [(folder_place, levels[index].scoped)] if index > 0 and folder_place is not None else []

        def read(ref: tuple[str, tuple[str, ...]]) -> str | None:
            file, key = ref
            for place, scoped in (own + [(core_place, levels[0].scoped)]) if file == source else []:
                path = reads.located(place, scoped).path
                if path is not None and path.casefold() in there:
                    doc = reads.document(place, scoped)
                    if doc is not None and doc.get(key) is not None:
                        return doc.get(key)
            wanted = levels[0].below.get(ref)  # what reap wants in the app's own file, your raw keys included
            return wanted if wanted is not None else reads.read_key(file, key)

        return read

    before = looks.loaded()
    below: str | None = None  # the name the core's level carries for its systems
    for index, level in enumerate(levels):
        scope = "core" if index == 0 else "content_folder"
        if index > 0 and folder_place is None:
            break
        looks.own(looks.path_of(scope, level.scoped))
        mine = {(each.file, each.key): each.value for each in level.changes if isinstance(each, KeyChange)}
        under = looks.carried if index == 0 else below
        change, name = looks.level(level.name, level.look, under, scope, level.scoped, mine, held(index))
        if index == 0:
            below = name
        if change is not None:
            level.changes.append(change)
            if index == 0:  # what a system's switch compares as where its own file doesn't hold it
                for other in levels[1:]:
                    other.below[(change.file, change.key)] = change.value
        elif index == 0 and level.look is not None:
            # the core's look sets no switch here, so its file isn't rewritten: what it holds is what its systems are under
            switch = looks.switch_ref
            in_core = held(0)(switch) if _holds_in(reads, core_place, levels[0].scoped, switch[1], there) else None
            for other in levels[1:]:
                if in_core is not None:
                    other.below[switch] = in_core
    if looks.loaded() > before:
        extension = posixpath.splitext(looks.path_of("core", levels[0].scoped) or "")[1]
        looks.others(listed, extension)


def _holds_in(reads: Reads, place: str, scoped: Scoped, key: tuple[str, ...], there: set[str]) -> bool:
    """Whether a core's or a system's own file is on the device and holds a key."""
    path = reads.located(place, scoped).path
    if path is None or path.casefold() not in there:
        return False
    doc = reads.document(place, scoped)
    return doc is not None and doc.get(key) is not None


def _levels(
    apps: Apps, settings: dict[str, Setting], run: DeviceRun, work: AppWork, core: str, stored: StoredCore,
    systems: list[tuple[str, dict]], per_folder: bool, app_below: dict[tuple[str, tuple[str, ...]], str],
    arrangement: Arrangement | None, storage: str, screen: Screen | None, drawn: Drawn, reach: Collection[str],
) -> tuple[list[_Level], list[Note]]:
    """What reap wants in one core's files, from the config and the facts alone: the core's level first, over the app's
    wanted values (`app_below`), then, for an app with a file `per_folder`, each of its `systems`' over the core's. A
    system whose folder is named as the core's own is, but for case, has no file of its own: the two names are one file
    where storage ignores case, so the core's file holds the system's values (PokeMini's, whose folder is `pokemini`). A
    system with no folder in the table is a note."""
    key, folders = work.key, apps.folders()
    library, mapping = stored.library_name, apps.core_mapping(core)
    own = mapping.settings if mapping is not None else {}  # the settings that reach this core

    def level(system: str | None, below: dict[tuple[str, tuple[str, ...]], str], scoped: Scoped) -> _Level:
        effects = effective(run.resolved, settings, app=key, core=core, system=system)
        ruled = any(settings[name].rule_for(each.value) is not None for name, each in effects.items() if name in work.mapping.settings)
        fit = Fit(screen)
        if system is not None and screen is not None and ruled:  # else nothing goes by the frame, and no options file is read for it
            fit = _frame(stored, core, system, screen, scoped, drawn)
        passed = {name for name in reach if name in own or not (name in effects and effects[name].where.startswith(("cores.", "systems.")))}
        changes = app_wanted(key, work.mapping, apps.stored(key), settings, effects, arrangement, storage=storage, fit=fit,
                             raw=work.raw, level=True, passed=passed)
        name, label = (core, f"cores.{core}") if system is None else (system, f"systems.{system}")
        shader = work.mapping.shader
        return _Level(name, label, scoped, changes, below, effects.get(shader.setting) if shader is not None else None)

    known = [system for system, _spec in systems if system in folders] if per_folder else []
    notes = [_no_folder_known(key, system) for system, _spec in systems if per_folder and system not in folders]
    shares = _shares_core_file(known, folders, library)
    first = level(shares, app_below, Scoped(library_name=library))
    under = {**app_below, **{(c.file, c.key): c.value for c in first.changes if isinstance(c, KeyChange)}}
    rest = [
        level(system, under, Scoped(library_name=library, content_folder=folders[system]))
        for system in known if system != shares
    ]
    return [first, *rest], notes


def _core_files(
    reads: Reads, key: str, located: Located, listed: list[str], levels: list[_Level], core_place: str,
    folder_place: str | None, app_level: list[KeyChange | Instruction | Note], mapping: Mapping, raw: list[KeyChange],
) -> list[KeyChange | Note]:
    """One core's files, `located` being its core file and `listed` what its folder holds: each of `levels`' files, when a
    value wanted there differs from the file below or the file is listed; then the layered-files check of what else the
    folder holds. A key reap wants no value for in the file below compares as what that file holds now, yours or the app's.
    A note a level's values give that the level below doesn't (a value that can't be encoded) is named by its level. A key of
    yours in `raw` that no setting writes is only the app's own file's: one of these files that holds another value for it
    wins for its games, and is left, with a note."""
    facts = reads.facts
    source = facts.places[core_place].keys_from
    twins = [path for path in listed if path != located.path and path.casefold() == located.path.casefold()]
    if located.path in listed or not (twins and reads.exists(located.path)):  # else storage ignores case: the core's own file
        twins = []
    ours = {located.path, *twins}
    there = located.path in listed or bool(twins)

    def held_below(key_path: tuple[str, ...], index: int) -> str | None:
        """What the files below a level hold for a key: the core's, for a system's, else the app's own."""
        core = reads.document(core_place, located.scoped) if index > 0 and there else None
        held = core.get(key_path) if core is not None else None
        return held if held is not None else reads.read_key(source, key_path)

    seen = {item.text for item in app_level if isinstance(item, Note)}
    got: list[KeyChange | Note] = []
    for index, level in enumerate(levels):
        got += _level_notes(key, level.label, level.changes, seen)
        if index == 0:  # the core's: what the systems' notes are told apart from
            seen = {item.text for item in level.changes if isinstance(item, Note)}
        place, scope = (core_place, "core") if index == 0 else (folder_place, "content_folder")
        path = located.path if index == 0 else reads.located(place, level.scoped).path
        ours.add(path)
        mine = {(each.file, each.key) for each in level.changes if isinstance(each, KeyChange)}
        alone = [each for each in raw if each.file == source and (each.file, each.key) not in mine]
        doc = reads.document(place, level.scoped) if alone and (path in listed or (index == 0 and twins)) else None
        for each in alone if doc is not None else []:
            held = doc.get(each.key)
            if held is not None and not _is(reads, mapping, source, each.key, held, each.value):
                shown = shown_name(place, path, level.scoped)
                got.append(Note(f"{key}: {shown} sets {'/'.join(each.key)} for the games it covers; reap leaves it"))
        differs = level.differs(source, lambda k, value: _is(reads, mapping, source, k, held_below(k, index), value))
        if differs or path in listed or (index == 0 and twins):
            got += [
                change if change.below is not None else replace(change, below=held_below(change.key, index))
                for change in rescope(level.changes, facts, scope, level.scoped, level.below)
            ]
    managed = dict.fromkeys(k for level in levels for _file, k in (*level.below, *_below(level.changes, source)))
    return got + _layers(reads, key, located, [path for path in listed if path not in ours], list(managed))


def _listed(reads: Reads, key: str, folder: str | None) -> tuple[list[str], list[Note]]:
    """The paths in a core's folder (None: not looked at), listed once when it is there. A folder reap can't list
    lists nothing, with a note: what it was for is only what's in it (writing.md#errors)."""
    if folder is None or not reads.exists(folder):
        return [], []
    try:
        return [f"{folder}/{name}" for name in _listing(reads.dev, folder)], []
    except DeviceError as exc:
        return [], [Note(f"{key}: can't list {folder}, so reap can't see the files in it: {exc}")]


def _layers(reads: Reads, key: str, located: Located, others: list[str], managed: list[tuple[str, ...]]) -> list[Note]:
    """The layered-files check (design decision 7): each of `others`, the rest of the core's folder, that is of the
    core file's kind (its extension: a folder's or a game's file) is read, and one that holds a key reap manages
    for the core or one of its systems (`managed`) gets a note, since it beats theirs for the games it covers; reap leaves
    it. One reap can't read or parse is a note too."""
    if not others:  # a core folder that isn't there, or can't be listed, has none
        return []
    place = reads.facts.places[located.place]
    extension = posixpath.splitext(located.path)[1]
    got = []
    for path in [path for path in others if path.endswith(extension)]:
        try:
            doc = parse(place.format, reads.dev.read(path))
        except (DeviceError, FormatError) as exc:
            got.append(Note(f"{key}: can't read {path} to see what it sets: {exc}"))
            continue
        found = next((k for k in managed if doc.get(k) is not None), None)
        if found is not None:
            got.append(Note(f"{key}: {path} sets {'/'.join(found)} for the games it covers; reap leaves it"))
    return got


def _frontend(apps: Apps, run: DeviceRun, key: str, mapping: Mapping) -> list[KeyChange | Note]:
    """A frontend's emulator for each enabled system (`frontend_changes`), from the config's systems, apps and
    cores and the folder table."""
    folders = apps.folders()
    got: list[KeyChange | Note] = []
    systems = []
    for system_id, spec in _enabled(run.values):
        if system_id not in folders:
            got.append(_no_folder_known(key, system_id))
            continue
        systems.append((system_id, folders[system_id], spec["emulator"], spec.get("core")))
    packages = {app: entry.get("package") or entry.get("pack_id") for app, entry in run.values["apps"].items()}
    builds = {core: tuple(build["id"] for build in entry["builds"]) for core, entry in run.values["cores"].items()}
    return got + frontend_changes(key, mapping, apps.stored(key), systems, packages, builds)
