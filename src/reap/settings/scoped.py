"""An app's files with one per scope value (docs/topics/writing.md#es-de-and-retroarchs-cores), for the settings step:
a frontend's emulator for each enabled system (`_frontend`), and the cores' and systems' settings in a layered stack
(`_layered`). `_scoped` gives the app's changes in all of them."""

from __future__ import annotations

import posixpath

from reap.appdata import Apps, Arrangement, Facts, Mapping, Setting
from reap.config.resolve import Resolved
from reap.config.settings import InEffect, effective
from reap.errors import DeviceError
from reap.run import DeviceRun
from reap.settings.files import AppWork, Reads, _listing
from reap.settings.formats import FormatError, parse
from reap.settings.places import Located, _alike, _plain, join_and, switched_off, within
from reap.settings.wanted import (
    Instruction, KeyChange, Note, Scoped, app_wanted, frontend_changes, rescope, your_folder,
)

# A core's and a system's files in a layered stack (writing.md#es-de-and-retroarchs-cores): which ones, from the config
# and the facts alone, with no device call.


def _written(mapping: Mapping) -> set[str]:
    """The files the mapping writes: its file routes' and its binds'."""
    files = {route.file for route in mapping.settings.values() if route.route == "file"}
    return files | ({mapping.binds.file} if mapping.binds is not None else set())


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
    """Whether any setting in `effects` (effective's) takes its value from `where`, such as `cores.snes9x.settings`."""
    return any(each.where == where for each in effects.values())


def _no_folder_notes(resolved: Resolved, settings: dict[str, Setting], app: str) -> list[Note]:
    """For an app with no file per content folder, a note for each enabled system it runs whose own settings the
    config sets: those settings don't reach it (docs/topics/settings.md#overrides-for-one-app-core-or-system)."""
    return [
        Note(f"{app}: has no file per folder, so systems.{system}.settings don't apply to it")
        for system, _spec in _runs(resolved.values, app)
        if _sets(effective(resolved, settings, app=app, system=system), f"systems.{system}.settings")
    ]


def _no_folder_known(app: str, system: str) -> Note:
    """The folder table has no folder for a system, so reap can't name the system's file."""
    return Note(f"{app}: no folder known for {system}; reap-scan folders import")


def _with_settings(
    resolved: Resolved, settings: dict[str, Setting], app: str, core: str, systems: list[tuple[str, dict]]
) -> list[str]:
    """The core, then each of its systems, whose own settings the config sets: what a switched-off note names."""
    got = [core] if _sets(effective(resolved, settings, app=app, core=core), f"cores.{core}.settings") else []
    return got + [
        system for system, _spec in systems
        if _sets(effective(resolved, settings, app=app, core=core, system=system), f"systems.{system}.settings")
    ]


def _level_notes(app: str, level: str, items: list, below: set[str]) -> list[Note]:
    """The notes `app_wanted` gave for a core's or a system's values (`level`, such as `cores.snes9x`) that the level
    below didn't (`below`, its note texts), named by the level: `retroarch (cores.snes9x) hotkeys.menu: …`. Each
    starts with the app's key, as every app_wanted note does."""
    return [
        Note(f"{app} ({level}){item.text.removeprefix(app)}")
        for item in items if isinstance(item, Note) and item.text not in below
    ]


# The work, with the device.


def _scoped(
    apps: Apps, settings: dict[str, Setting], run: DeviceRun, reads: Reads, work: AppWork,
    wanted: list[KeyChange | Instruction | Note], arrangement: Arrangement | None, storage: str,
    pending: dict[str, str],
) -> list[KeyChange | Note]:
    """The app's changes in the files of its scoped places, one file per scope value
    (docs/topics/writing.md#es-de-and-retroarchs-cores): a frontend's emulator for each enabled system, and the
    cores' and systems' settings in a layered stack. `wanted` is the app's own changes. While a file those are in
    isn't there yet, none: a scoped file is created only once the app's first run has made its own files. Then a
    change that would be written (one whose value differs from what applies without the file) gives one note in
    place of the work, its notes included; with none such, the work's notes stand alone. An own file inside a
    `pending` place isn't asked for: it's neither read nor written until you pick it."""
    key, mapping, facts = work.key, work.mapping, reads.facts
    own = {item.file for item in wanted if isinstance(item, KeyChange) and item.scoped is None}
    own = {file for file in own if not any(within(facts, file, place) for place in pending)}
    missing = any(reads.document(file) is None for file in own)  # read first: then no scoped folder is looked at
    got: list[KeyChange | Note] = []
    if mapping.emulator is not None:
        got += _frontend(apps, run, key, mapping)
    got += _layered(apps, settings, run, reads, work, wanted, arrangement, storage, look=not missing)
    if not missing:
        return got
    if any(isinstance(item, KeyChange) and (item.below is None or item.value != item.below) for item in got):
        return [Note(f"{key}: its own files aren't there yet; its per-core and per-system files follow on a later"
                     " run")]
    return [item for item in got if not isinstance(item, KeyChange)]


def _layered(
    apps: Apps, settings: dict[str, Setting], run: DeviceRun, reads: Reads, work: AppWork,
    wanted: list[KeyChange | Instruction | Note], arrangement: Arrangement | None, storage: str, look: bool,
) -> list[KeyChange | Note]:
    """The cores' and systems' settings in a layered stack: for each core of the enabled systems the app runs, the
    file of its `core` place, then each of its systems' files of the `content_folder` place, both the `stack` places
    that take their keys from a file the mapping writes (RetroArch's overrides, over retroarch.cfg). A core with no
    stored facts is a note when the config sets its settings or one of its systems'. While a key switches the
    core's files off, none are written, and one note for the app names the cores and systems whose settings won't
    take effect. A system with settings on an app with no such file per folder is a note. Without `look` (the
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
        located = reads.located(core_place, Scoped(library_name=stored.library_name))
        if located.path is None and located.how == "unknown" and off is not None:
            unused += _with_settings(run.resolved, settings, key, core, on_core)
            continue
        folder = posixpath.dirname(located.path) if look and located.path is not None else None
        listed, notes = _listed(reads, key, folder)
        got += notes
        got += _core_files(apps, settings, run, reads, work, core, located, listed, on_core, folder_place, wanted,
                           arrangement, storage)
    if unused:
        condition, value = off
        got.append(Note(f"{key}: {'/'.join(condition.key)} is {value}, so the settings for {join_and(unused)} won't"
                        " take effect"))
    return got


def _core_files(
    apps: Apps, settings: dict[str, Setting], run: DeviceRun, reads: Reads, work: AppWork, core: str,
    located: Located, listed: list[str], systems: list[tuple[str, dict]], folder_place: str | None,
    app_level: list[KeyChange | Instruction | Note], arrangement: Arrangement | None, storage: str,
) -> list[KeyChange | Note]:
    """One core's files, `located` being its core file and `listed` what its folder holds: that file when the config
    sets the core's settings or the file is listed (design decision 4), its absent keys comparing as the app's own
    file's wanted values (in `app_level`, the app's own changes); then each of its `systems`' folder files the same
    way, an absent key comparing as the core's wanted value, else the app's; then the layered-files check of what
    else the folder holds. A note the core's or a system's values give that the level below doesn't (a value that
    can't be encoded) is named by its level."""
    key, facts, mapping, stored = work.key, reads.facts, work.mapping, apps.stored(work.key)
    below = _below(app_level, facts.places[located.place].keys_from)
    effects = effective(run.resolved, settings, app=key, core=core)
    changes = app_wanted(key, mapping, stored, settings, effects, arrangement, storage=storage)
    got: list[KeyChange | Note] = list(
        _level_notes(key, f"cores.{core}", changes, {item.text for item in app_level if isinstance(item, Note)})
    )
    if _sets(effects, f"cores.{core}.settings") or located.path in listed:
        got += rescope(changes, facts, "core", located.scoped, below)
    ours = {located.path}
    if folder_place is not None:
        under = {**below, **_below(changes, facts.places[folder_place].keys_from)}
        seen = {item.text for item in changes if isinstance(item, Note)}  # the core level's notes
        folders = apps.folders()
        for system, _spec in systems:
            if system not in folders:
                got.append(_no_folder_known(key, system))
                continue
            scoped = Scoped(library_name=located.scoped.library_name, content_folder=folders[system])
            path = reads.located(folder_place, scoped).path
            ours.add(path)
            theirs = effective(run.resolved, settings, app=key, core=core, system=system)
            if _sets(theirs, f"systems.{system}.settings") or path in listed:
                wanted = app_wanted(key, mapping, stored, settings, theirs, arrangement, storage=storage)
                got += _level_notes(key, f"systems.{system}", wanted, seen)
                got += rescope(wanted, facts, "content_folder", scoped, under)
    return got + _layers(reads, key, located, [path for path in listed if path not in ours], below)


def _listed(reads: Reads, key: str, folder: str | None) -> tuple[list[str], list[Note]]:
    """The paths in a core's folder (None: not looked at), listed once when it is there. A folder reap can't list
    lists nothing, with a note: what it was for is only what's in it (writing.md#errors)."""
    if folder is None or not reads.exists(folder):
        return [], []
    try:
        return [f"{folder}/{name}" for name in _listing(reads.dev, folder)], []
    except DeviceError as exc:
        return [], [Note(f"{key}: can't list {folder}, so reap can't see the files in it: {exc}")]


def _layers(
    reads: Reads, key: str, located: Located, others: list[str], below: dict[tuple[str, tuple[str, ...]], str]
) -> list[Note]:
    """The layered-files check (design decision 7): each of `others`, the rest of the core's folder, that is of the
    core file's kind (its extension: a folder's or a game's file) is read, and one that holds a key reap manages
    for the core gets a note, since it beats the core's file for the games it covers; reap leaves it. One reap
    can't read or parse is a note too."""
    if not others:  # a core folder that isn't there, or can't be listed, has none
        return []
    place = reads.facts.places[located.place]
    extension = posixpath.splitext(located.path)[1]
    managed = [k for _file, k in below]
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
