"""Where each of an app's places is now, and how it moves to your folder (docs/topics/writing.md#places): one set of
rules for every place of every app, over its stored scan's `at`, `moved_by` and `marker`
(docs/topics/scanning.md#places), what the app can reach on this device (reap.access), the keys reap reads, Android's
grant table and the folders on the device.

Two roots, kept apart:
- **The primary volume, `PRIMARY`** (`/storage/emulated/0`), is where Android puts an app's own default folders:
  the `app_external` base (`<PRIMARY>/Android/data/<package>/files`) and the `shared` base (`<PRIMARY>` itself),
  whatever `device.storage` is.
- **`device.storage`** is where your folders live. It only resolves `folders.*` and `data_folder`, through
  `absolute`, before they reach the AppContext (which holds them absolute, so has no storage of its own): an SD-card
  `device.storage` moves your folders, never where the app keeps its own."""

from __future__ import annotations

import itertools
import re
from collections.abc import Mapping
from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Callable, Iterable

from reap.access import Access
from reap.appdata import Alternative, Condition, Facts, Key, Mover, Place, find_key, raw_text
from reap.config.paths import PRIMARY, absolute, alike as _alike, plain as _plain, volume_of
from reap.device.facts import uri_to_path
from reap.settings.wanted import Instruction, KeyChange, Note, Scoped, join_and

_UNSET = "default"  # RetroArch's value for a path key left unset; its stored keys carry no default of their own
_VOLUME_ROOT = r"(?:/storage/emulated/0|/sdcard|/storage/[0-9A-F]{4}-[0-9A-F]{4})"  # the primary volume or an SD card
# What Android 11+'s folder picker won't grant: a volume's root, its Download folder (a subfolder is fine), and its
# Android/data and Android/obb folders with everything under them (to confirm on a device in phase 6)
_PICKER_REFUSES = re.compile(_VOLUME_ROOT + r"(?:/Download|/Android/(?:data|obb)(?:/.*)?)?")

_CONTROLLER = "{controller}"  # in an unscoped file's path: the pad's name
_NOT_IN_A_NAME = re.compile(r'[/\\:?*|"<>]')  # an app puts another character for one of these in a file's name, its own

SYSTEM_PURPOSES = ("bios", "firmware")  # system files, which reap.settings.system_files brings to each place
DATA_FOLDER = "data_folder"  # the label a data place's move is listed and recorded under

# A value for a key, by file and key path, that stands in for what the file holds when a condition is judged: the value
# in effect at the level a scoped file is for, which an override may set for one core or one folder.
Given = Mapping[tuple[str, tuple[str, ...]], str]
_NONE_GIVEN: Given = MappingProxyType({})

__all__ = [  # PRIMARY, absolute and volume_of: reap.config.paths'; join_and: reap.settings.wanted's
    "DATA_FOLDER", "PRIMARY", "SYSTEM_PURPOSES", "AppContext", "FolderMove", "Given", "Located", "absolute", "conditions",
    "data_place", "holds_instead", "is_default", "is_volume_root", "join_and", "locate", "move", "named_after_pad",
    "picker_refuses", "switched_off", "system_files", "volume_of", "within",
]


@dataclass(frozen=True)
class FolderMove:
    """A place's folder changing while the old one holds anything (docs/topics/writing.md#moving-files-when-a-folder-
    changes): `count` items in `old` that the app won't see once it uses `new`. `by` is the mover that changes it,
    `key` or `picker`: `apply --move-files` moves a key's files before the key is written, and a pick's after the
    app's files are written (so a file reap writes in the old folder moves too) and before the pick is listed. `stays`
    is for a ROM folder, whose items reap never moves: `plan` only warns about them. `default` is whether the app uses `old`
    by itself (`is_default`): any other folder may have your games in it."""

    app: str
    place: str
    old: str
    new: str
    count: int
    by: str
    stays: bool = False
    default: bool = False


@dataclass(frozen=True)
class Located:
    """Where a place is now: its `path` (None when reap can't tell) and `volume`, and `how` reap knows: `at` (its
    default here), `key` (a key's value, or a picked URI kept in a key), `grant` (Android's grant table), `marker` (its
    marker in one folder reap knows about), `both` (its marker in two or more), `unknown`, `private` (the app's own
    storage, which adb can't reach) or `unnamed` (a file named after the pad, whose name reap can't use). `note` is
    what `plan` says about it. `looked` holds the folders the marker search looked in, and `found` the folders it
    found the marker in for `both`, for this place or the place it's inside, so a place reap can't find can say
    where it looked or what it found. `scoped` names which of a scoped place's files it is."""

    place: str
    path: str | None
    volume: str
    how: str
    note: str | None = None
    looked: tuple[str, ...] = ()
    found: tuple[str, ...] = ()
    scoped: Scoped | None = None


@dataclass
class AppContext:
    """What `locate` and `move` read for one app on one device. `folders` maps each `folders.*` setting to your folder,
    absolute, but for one set to `none`; `data_folder` is the app's, absolute, when you set one. `read_key(file, key)` is
    the key's value in the file as reap read it, None when the file can't be read or lacks the key. `grants` are the
    folders Android's grant table holds for the app's uid; `exists` asks the device whether a path is there; `last_found`
    maps a place to the folder where reap last found its marker (`state.json`). `controller` is the pad's name in the
    arrangement the binds use, for a file named after it; None for a model with no controller facts."""

    app: str
    package: str
    facts: Facts
    access: Access
    device_sdk: int
    data_folder: str | None
    folders: dict[str, str]
    read_key: Callable[[str, tuple[str, ...]], str | None]
    grants: list[str]
    exists: Callable[[str], bool]
    last_found: dict[str, str]
    controller: str | None = None


def is_volume_root(path: str) -> bool:
    """Whether a folder is a volume's root, which holds everything on the volume, not one app's files."""
    return re.fullmatch(_VOLUME_ROOT, path.rstrip("/")) is not None


def within(facts: Facts, name: str, outer: str, _seen: frozenset[str] = frozenset()) -> bool:
    """Whether place `name` is inside place `outer` by its facts: an `at` alternative based on `outer`, or on a place
    inside it (ES-DE's `es_settings.xml` is inside its data folder), so it moves when `outer` does."""
    if name in _seen or name not in facts.places:
        return False
    bases = {alternative.base for alternative in facts.places[name].at}
    return outer in bases or any(within(facts, base, outer, _seen | {name}) for base in bases if base in facts.places)


def data_place(facts: Facts) -> str | None:
    """The name of the app's data place, the one whose purpose is `data`; None when it has none."""
    return next((name for name, place in facts.places.items() if place.purpose == "data"), None)


def _wanted(ctx: AppContext, place: Place) -> str | None:
    """The folder you want the place in: `data_folder` for the data place, else your folder for its purpose."""
    return ctx.data_folder if place.purpose == "data" else ctx.folders.get(place.purpose)


def _private(ctx: AppContext, conditions: Iterable[Condition]) -> bool:
    """A condition on a key in a file whose every `at` is private: reap can't read it, so can't tell if it holds."""
    return any(all(alternative.base == "private" for alternative in ctx.facts.places[c.file].at) for c in conditions)


def _base(ctx: AppContext, base: str, seen: frozenset[str]) -> tuple[str | None, Located | None]:
    """A base's folder on this device, and, for a base that is another place reap can't place, that place's Located.
    `app_external` and `shared` are on the primary volume, whatever `device.storage` is; `private`, `none` and
    `beside_rom` give no one folder."""
    if base == "app_external":
        return f"{PRIMARY}/Android/data/{ctx.package}/files", None
    if base == "shared":
        return PRIMARY, None
    if base in ctx.facts.places:
        located = locate(ctx, base, seen)
        return located.path, (located if located.path is None else None)
    return None, None


def _under(base: str, path: str | None) -> str:
    return f"{base}/{path}" if path else base


def _path(ctx: AppContext, alternative: Alternative, scoped: Scoped | None) -> str | None:
    """An alternative's path, with a scoped place's placeholders filled for one of its files, or the pad's name in an
    unscoped one's."""
    path = alternative.path
    if path and scoped is not None:
        return scoped.fill(path)
    return path.replace(_CONTROLLER, ctx.controller) if path and ctx.controller is not None else path


def named_after_pad(place: Place) -> bool:
    """An unscoped file with the pad's name in its path (Flycast's `mappings/Android_{controller}.cfg`). The app makes
    one as it first hears from the pad, not at its first start."""
    return place.scope is None and any(_CONTROLLER in (alternative.path or "") for alternative in place.at)


def _unnamed(ctx: AppContext, name: str, place: Place) -> str | None:
    """Why reap can't name a file named after the pad, or None when it can or the file isn't."""
    if not named_after_pad(place):
        return None
    if ctx.controller is None:
        return f"{ctx.app}: {name} is named after the pad, and there are no controller facts for this model"
    if _NOT_IN_A_NAME.search(ctx.controller):
        return f"{ctx.app}: {name} is named after the pad, and {ctx.controller!r} isn't a file name"
    return None


def _under_data(ctx: AppContext, value: str, seen: frozenset[str]) -> str | None:
    """A relative key value: under the data place, when reap can place it."""
    data = data_place(ctx.facts)
    folder = locate(ctx, data, seen).path if data is not None else None
    return f"{folder}/{value}" if folder is not None else None


def _grant(ctx: AppContext, place: Place, grants: list[str]) -> str | None:
    """The one of the app's `grants` that is this place, as the app holds it: the one on your folder for it, by any of that
    folder's names, else the only one holding its marker."""
    wanted = _wanted(ctx, place)
    yours = [grant for grant in grants if wanted is not None and _alike(grant) == _alike(wanted)]
    if yours:
        return yours[0]
    if place.marker is not None:
        marked = [grant for grant in grants if ctx.exists(f"{grant}/{place.marker}")]
        if len(marked) == 1:
            return marked[0]
    return None


def _entries(ctx: AppContext, file: str, key: Key) -> list[str]:
    """A list key's values in the file, in order: as many as its count says, or, for an app that writes no count, up to
    the first number the file doesn't hold."""
    count = key.list_.count
    if isinstance(count, tuple):
        held = ctx.read_key(file, count) or ""
        count = int(held) if held.isdecimal() else 0
    numbers = range(key.list_.first, key.list_.first + count) if count is not None else itertools.count(key.list_.first)
    got = []
    for number in numbers:
        value = ctx.read_key(file, tuple(part.replace("{n}", str(number)) for part in key.key))
        if value is not None:
            got.append(value)
        elif count is None:
            break
    return got


def _picked(ctx: AppContext, mover: Mover) -> list[str]:
    """The folders the app holds by `mover`'s pick, where reap can read it: each grant whose folder is there, or each entry of
    the key that keeps the pick, a list's or the only one. A grant whose folder isn't there is none: Android keeps a grant on a
    folder that was renamed, or picked again elsewhere (ES-DE runs its setup again when its folder is gone), and the place is
    then found as one reap can't name."""
    if mover.kept == "grant":
        return [grant for grant in ctx.grants if ctx.exists(grant)]
    if mover.kept != "key":
        return []
    stored = find_key(ctx.facts, mover.file, mover.key)
    listed = stored is not None and stored.list_ is not None
    entries = _entries(ctx, mover.file, stored) if listed else [ctx.read_key(mover.file, mover.key) or ""]
    return [path for entry in entries if (path := uri_to_path(entry)) is not None]


def _read(ctx: AppContext, place: Place, mover: Mover, seen: frozenset[str]) -> tuple[str, str] | None:
    """The path a mover reap can read gives, and how; None when it gives none."""
    if mover.by == "key":
        value = ctx.read_key(mover.file, mover.key)
        stored = find_key(ctx.facts, mover.file, mover.key)
        if not value or value == _UNSET or (stored is not None and value == stored.default):
            return None
        path = value if value.startswith("/") else _under_data(ctx, value, seen)
        return (path, "key") if path is not None else None
    if mover.by == "picker" and mover.kept == "key":
        picked, stored = _picked(ctx, mover), find_key(ctx.facts, mover.file, mover.key)
        if stored is not None and stored.list_ is not None:  # each pick adds one: yours is there, or it isn't
            wanted = _wanted(ctx, place)
            return (wanted, "key") if wanted is not None and _alike(wanted) in map(_alike, picked) else None
        return (picked[0], "key") if picked else None
    if mover.by == "picker" and mover.kept == "grant":
        grant = _grant(ctx, place, _picked(ctx, mover))
        return (grant, "grant") if grant is not None else None
    return None


def _in_sdk(ctx: AppContext, alternative: Alternative) -> bool:
    if alternative.sdk is None:
        return True
    lowest, highest = alternative.sdk
    return (lowest is None or ctx.device_sdk >= lowest) and (highest is None or ctx.device_sdk <= highest)


def _unknowable(ctx: AppContext, alternative: Alternative) -> bool:
    """A `when: key` on a private file, on an SDK it covers: reap can't tell whether it holds."""
    return alternative.when == "key" and _private(ctx, alternative.if_) and _in_sdk(ctx, alternative)


def _value(ctx: AppContext, condition: Condition, given: Given = _NONE_GIVEN) -> str | None:
    """A condition's key as the app reads it: the value `given` for it, else its value in the file, else, where the file
    doesn't hold it, the stored key's default (RetroArch's auto_overrides_enable is on when retroarch.cfg has no line
    for it)."""
    if (condition.file, condition.key) in given:
        return given[(condition.file, condition.key)]
    value = ctx.read_key(condition.file, condition.key)
    if value is None:
        stored = find_key(ctx.facts, condition.file, condition.key)
        value = stored.default if stored is not None else None
    return value


def _holds(ctx: AppContext, alternative: Alternative, given: Given = _NONE_GIVEN) -> bool:
    if not _in_sdk(ctx, alternative):
        return False
    if alternative.when == "always":
        return True
    if alternative.when == "path_access":
        return ctx.access.can_read(alternative.volume) and ctx.access.can_write(alternative.volume)
    if alternative.when == "key":
        return all(_value(ctx, c, given) == c.is_ for c in alternative.if_)
    return False  # in_roms: each game's own folder, never one place; fallback: a working device never gets there


def _holding(ctx: AppContext, place: Place, given: Given = _NONE_GIVEN) -> Alternative | None:
    """The first `at` alternative whose `when` holds here. One whose `when: key` is on a private file ends the search:
    reap can't tell whether it holds, and taking a later one would be a guess."""
    for alternative in place.at:
        if _unknowable(ctx, alternative):
            return None
        if _holds(ctx, alternative, given):
            return alternative
    return None


def conditions(ctx: AppContext, name: str) -> tuple[Condition, ...]:
    """The conditions place `name` is in use under: its first `when: key` alternative's on this device's SDK; none
    where it has no such alternative."""
    place = ctx.facts.places[name]
    return next((a.if_ for a in place.at if a.when == "key" and _in_sdk(ctx, a)), ())


def switched_off(ctx: AppContext, name: str, given: Given = _NONE_GIVEN) -> tuple[Condition, str] | None:
    """Why place `name` isn't in use here, when a key switches it off (RetroArch's auto_overrides_enable): no `at`
    alternative holds, and the first `when: key` one has a condition its key doesn't meet. Returns that condition and
    the value read; None when an alternative holds, none is on a key, or reap can't tell: a key in a private file, or
    one the file doesn't hold that has no stored default (with one, the key reads as it). `given` holds the values to
    judge by in place of the file's: those in effect at the level a scoped file is for."""
    place = ctx.facts.places[name]
    if _holding(ctx, place, given) is not None:
        return None
    for alternative in place.at:  # none holds up to where _holding stops: a key reap can't read
        if _unknowable(ctx, alternative):
            return None
        if alternative.when == "key" and _in_sdk(ctx, alternative):
            condition = next(c for c in alternative.if_ if _value(ctx, c, given) != c.is_)
            value = _value(ctx, condition, given)
            return (condition, value) if value is not None else None
    return None


def _searches(ctx: AppContext, place: Place) -> bool:
    """Whether reap looks for the place's marker: something moves it where reap can't read (a preference, a first-run
    pick, a picker kept privately or a grant reap couldn't name), or a condition on it is in a private file."""
    hidden = any(m.by in ("preference", "first_run") or (m.by == "picker" and m.kept != "key") for m in place.moved_by)
    conditions = [c for m in place.moved_by for c in m.needs] + [c for a in place.at if a.when == "key" for c in a.if_]
    return hidden or _private(ctx, conditions)


def _candidates(
    ctx: AppContext, name: str, place: Place, seen: frozenset[str], scoped: Scoped | None, given: Given = _NONE_GIVEN
) -> list[str]:
    """The folders reap knows about for a place, in order, each once: yours; each `at` alternative's that resolves and
    may hold here (one the app can't reach holds only a stale copy); each first_run mover's `to`; and where reap last
    found the marker."""
    folders = [_wanted(ctx, place)]
    for alternative in place.at:
        if _holds(ctx, alternative, given) or _unknowable(ctx, alternative):
            base, _ = _base(ctx, alternative.base, seen)
            folders.append(_under(base, _path(ctx, alternative, scoped)) if base is not None else None)
    folders += [_base(ctx, m.to, seen)[0] for m in place.moved_by if m.by == "first_run" and m.to is not None]
    folders.append(ctx.last_found.get(name))
    return list(dict.fromkeys(folder for folder in folders if folder is not None))


def _search(
    ctx: AppContext, name: str, place: Place, seen: frozenset[str], inner: Located | None, scoped: Scoped | None,
    given: Given = _NONE_GIVEN,
) -> Located:
    """The marker search (docs/topics/writing.md#where-a-place-is-now, a place moved privately)."""
    carried, looked = (inner.note, inner.looked) if inner is not None else (None, ())
    if place.marker is None:
        return Located(name, None, "primary", "unknown", carried, looked)
    candidates = _candidates(ctx, name, place, seen, scoped, given)
    found = [folder for folder in candidates if ctx.exists(f"{folder}/{place.marker}")]
    if len(found) == 1:
        folder, wanted = found[0], _wanted(ctx, place)
        due = wanted is not None and folder != wanted
        note = f"{ctx.app}'s {place.purpose or name} is in {folder}, not yet in {wanted}" if due else None
        return Located(name, folder, volume_of(folder), "marker", note)
    if found:
        note = f"{ctx.app}'s {name} is in {join_and(found)}: reap changes neither"
        return Located(name, None, "primary", "both", note, found=tuple(found))
    return Located(name, None, "primary", "unknown", carried, tuple(candidates))


def _beside_rom(ctx: AppContext, name: str, place: Place, located: Located) -> Located:
    """A place kept beside each game under the app's ROM folder (`when: in_roms`) is that for those games, and where
    reap located it for the rest: the note says both, after any note of its own."""
    if not any(alternative.when == "in_roms" for alternative in place.at):
        return located
    what, rest = place.purpose or name, located.path or "a folder it picks"
    both = f"{ctx.app} keeps {what} for a game under its ROM folder beside the game; {rest} for the rest"
    return replace(located, note=f"{located.note}; {both}" if located.note else both)


def locate(
    ctx: AppContext, name: str, _seen: frozenset[str] = frozenset(), scoped: Scoped | None = None,
    given: Given = _NONE_GIVEN,
) -> Located:
    """Where place `name` is now (docs/topics/writing.md#where-a-place-is-now): the first mover reap can read that
    gives a path; else its first `at` alternative that holds here, unless a mover needs a key reap can't read; else,
    for a place moved where reap can't read or under a condition it can't read, the marker search. A place inside
    another that reap can't place takes that place's `how` and `note`. A place beside the ROM for games under the
    ROM folder says so, with where the rest are. A scoped place is located one file at a time, `scoped` filling its
    path's placeholders; a placeholder it can't fill raises ValueError, as does a scoped place asked for without it.
    `given` holds the values this place's own `when: key` conditions are judged by, in place of the file's."""
    place = ctx.facts.places[name]
    if place.scope is not None and scoped is None:
        raise ValueError(f"{ctx.app}'s {name} has a file per {place.scope}, and locate wasn't told which")
    if name in _seen:
        return Located(name, None, "primary", "unknown", f"{ctx.app}'s places refer to each other in a loop")
    located = _beside_rom(ctx, name, place, _locate(ctx, name, _seen, scoped, given))
    return located if scoped is None else replace(located, scoped=scoped)


def _locate(ctx: AppContext, name: str, _seen: frozenset[str], scoped: Scoped | None, given: Given) -> Located:
    place = ctx.facts.places[name]
    unnamed = _unnamed(ctx, name, place)
    if unnamed is not None:
        return Located(name, None, "primary", "unnamed", unnamed)
    seen = _seen | {name}
    for mover in place.moved_by:
        got = _read(ctx, place, mover, seen)
        if got is not None:
            return Located(name, got[0], volume_of(got[0]), got[1])
    inner = None
    alternative = None if _private(ctx, (c for m in place.moved_by for c in m.needs)) else _holding(ctx, place, given)
    if alternative is not None:
        if alternative.base == "private":
            return Located(name, None, "primary", "private")
        base, inner = _base(ctx, alternative.base, seen)
        if base is not None:
            path = _under(base, _path(ctx, alternative, scoped))
            return Located(name, path, volume_of(path), "at")
    if _searches(ctx, place):
        return _search(ctx, name, place, seen, inner, scoped, given)
    if inner is not None:
        return Located(name, None, "primary", inner.how, inner.note, inner.looked, inner.found)
    return Located(name, None, "primary", "unknown")


def _label(ctx: AppContext, name: str, place: Place) -> str:
    """What a move is recorded under: `data_folder`, or the purpose's setting, with the place's name when the app has
    more than one place of that purpose (so their instructions don't share a record)."""
    if place.purpose == "data":
        return DATA_FOLDER
    alike = [other for other in ctx.facts.places.values() if other.purpose == place.purpose]
    return f"folders.{place.purpose}" if len(alike) == 1 else f"folders.{place.purpose}.{name}"


def preference_labels(ctx: AppContext) -> dict[tuple[str, tuple[str, ...]], str]:
    """The key behind each preference that moves a folder you have a setting for, with what that move is recorded under."""
    return {
        (key.file, key.key): _label(ctx, name, place) for name, place in ctx.facts.places.items() if place.purpose is not None
        for mover in place.moved_by if mover.by == "preference" for key in ctx.facts.keys if key.key[-1] == mover.name
    }


def picker_refuses(app: str, what: str, folder: str) -> Note | None:
    """What to say of a folder to pick as the app's `what` folder when Android's picker won't grant it; None when it will."""
    if _PICKER_REFUSES.fullmatch(folder.rstrip("/")):
        return Note(f"{app}'s {what} folder can't be {folder}: the picker refuses it")
    return None


def _reads_back(mover: Mover) -> bool:
    """Whether reap can see a pick once it's made: one kept in the grant table or in a key."""
    return mover.by == "picker" and mover.kept in ("grant", "key")


def _shown(ctx: AppContext, condition: Condition) -> str:
    """A condition on a key as the app's screen shows it, `<label> = <value>`, a switch as on or off; by the key itself where
    the stored scan has no label for it."""
    stored = find_key(ctx.facts, condition.file, condition.key)
    if stored is None or stored.label is None:
        return f"{'/'.join(condition.key)} = {condition.is_}"
    if stored.type == "bool":
        return f"{stored.label} = {'on' if condition.is_ == raw_text(ctx.facts, stored, True) else 'off'}"
    return f"{stored.label} = {dict(stored.values or ()).get(condition.is_) or condition.is_}"


def _chosen(ctx: AppContext, place: Place, located: Located, key: Key) -> str:
    """Where the app keeps a place that `key`, a private preference, chooses among the app's own places: the folder it is in
    here, or the place it is inside where reap can't place that. reap can't read the preference, so the note names it."""
    alternative = _holding(ctx, place)
    outer = ctx.facts.places.get(alternative.base) if alternative is not None else None
    inside = f"its {outer.purpose or alternative.base} folder" if outer is not None else "a folder reap can't see"
    where = f"{ctx.app} keeps its {place.purpose} in {located.path or inside}"
    return f"{where}, unless {key.label or '/'.join(key.key)} in the app says otherwise"


def _by(
    ctx: AppContext, name: str, place: Place, mover: Mover, located: Located, wanted: str, label: str
) -> KeyChange | Instruction | Note | None:
    """What one mover does to move the place to `wanted`; None when it doesn't work here. A pick that reap can read back is
    listed until it's made."""
    what = place.purpose or "data"
    if mover.by == "key":
        volume = volume_of(wanted)
        if not ctx.access.can_read(volume) or (place.purpose != "roms" and not ctx.access.can_write(volume)):
            return None
        stored = find_key(ctx.facts, mover.file, mover.key)
        if stored is not None and stored.list_ is not None:
            return Note(f"{ctx.app}'s {name} is a list key; adding to it isn't built")
        return KeyChange(mover.file, mover.key, wanted, label, folder=wanted)
    if mover.by == "picker":
        if refused := picker_refuses(ctx.app, what, wanted):
            return refused
        needs = " and ".join(_shown(ctx, condition) for condition in mover.needs)
        first = f"; first set {needs} in the app" if needs else ""
        text = f"pick {wanted} as {ctx.app}'s {what} folder{first}"
        return Instruction(label, text, folder=wanted, repeats=_reads_back(mover))
    if mover.by == "preference":
        stored = next((key for key in ctx.facts.keys if key.key[-1] == mover.name), None)
        if stored is not None and stored.type == "enum":  # a choice of the app's own places, so no folder of yours
            return Note(_chosen(ctx, place, located, stored))
        ref = (stored.file, stored.key) if stored is not None else None
        return Instruction(label, f"set {ctx.app}'s {mover.name} to {wanted} in the app", ref=ref)
    if mover.by == "first_run":
        if located.path is None:
            return Instruction(label, f"when {ctx.app} first runs, choose {wanted} as its {what} folder", folder=wanted)
        return Note(f"{ctx.app}'s {what} folder is {located.path} and can't move: reap never clears an app's data")
    return None  # launcher: reap keeps what the app's own launcher passes


def system_files(app: str, located: list[Located]) -> Note:
    """Where the app expects its system files, for one or more of its system-files places, each folder once."""
    wheres = list(dict.fromkeys(place.path or "a folder you pick in the app" for place in located))
    return Note(f"{app} expects its system files in {join_and(wheres)}")


def _in_place(ctx: AppContext, place: Place, mover: Mover, located: Located, wanted: str) -> bool:
    """Whether `place` is in `wanted` already, so that `mover` has nothing to do. A folder to pick counts by any of its names;
    a key is still written in the form reap writes. Where reap can read a pick back and it isn't there, a ROM folder is still to
    pick, even one that is the app's default. Any other place can be in use without a pick, at its default or in the app's own
    folder; elsewhere, its marker in `wanted` says its files are there, not that the app holds the folder."""
    if mover.by != "picker" or located.path is None:
        return located.path == wanted
    if _reads_back(mover) and located.how in ("at", "marker"):  # found, but not by its pick
        own, _ = _base(ctx, "app_external", frozenset())
        if place.purpose == "roms" or (located.how == "marker" and _alike(wanted) != _alike(own)):
            return False
    return _alike(located.path) == _alike(wanted)


def move(ctx: AppContext, name: str, located: Located, wanted: str) -> KeyChange | Instruction | Note | None:
    """How place `name` moves from where it is to `wanted` (docs/topics/writing.md#moving-a-place-to-your-folder): the
    first of its movers that works here; None when it's there already. A place nothing moves stays put, with a note; the
    data place stays put without one."""
    place = ctx.facts.places[name]
    label = _label(ctx, name, place)
    for mover in place.moved_by:
        if _in_place(ctx, place, mover, located, wanted):
            return None
        got = _by(ctx, name, place, mover, located, wanted, label)
        if got is not None:
            return got
    if located.path == wanted or place.purpose == "data":
        return None
    unseen = "a folder reap can't see"
    return Note(f"{ctx.app} keeps its {place.purpose} in {located.path or unseen}")


def is_default(ctx: AppContext, name: str, folder: str) -> bool:
    """Whether the app uses `folder` for place `name` by itself: it's in the app's own storage, or where the place's `at` puts it
    here, which a key or a pick may name all the same (RetroArch writes the folders it uses by default into its cfg)."""
    if f"{_alike(folder)}/".startswith(_alike(f"{PRIMARY}/Android/data/{ctx.package}") + "/"):
        return True
    alternative = _holding(ctx, ctx.facts.places[name])
    base = _base(ctx, alternative.base, frozenset({name}))[0] if alternative is not None else None
    return base is not None and _alike(folder) == _alike(_under(base, alternative.path))


def holds_instead(ctx: AppContext, name: str, known: dict[str, str], asked: set[str]) -> list[str]:
    """The folders in `known` that the app holds by a pick for place `name` and isn't `asked` for, by the name each has there, in
    that order. `known` has each folder as `_alike` gives it, so one counts by any of its names. One that isn't in it is left out:
    it may be one you added yourself, or another place's, since a grant doesn't say what it's for."""
    held = {_alike(folder) for mover in ctx.facts.places[name].moved_by for folder in _picked(ctx, mover)}
    instead = held - {_alike(folder) for folder in asked}
    return [shown for folder, shown in known.items() if folder in instead]
