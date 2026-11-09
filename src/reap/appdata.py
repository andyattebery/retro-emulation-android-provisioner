"""reap's stored facts about each app: the stored scan and the mapping in reap/data/apps
(docs/topics/scanning.md#the-two-files-for-each-app).

The stored scan is a closed schema. Every vocabulary below is the one scanning.md lists, and a value
outside it is refused when the object is built, so a scanner can't invent one. It is written in a fixed
order, one place, one system and one key per line, and loading refuses a file that isn't byte for byte
what dump_stored writes for its facts: a hand edit that breaks that form fails at once, and one that keeps
it shows as a change in the next scan. It keeps no line numbers: a Scan carries them in `where`, for the
report only.

The mapping is edited by people. load_mapping checks its shape, every block a closed set of fields, and
check_mapping checks what it names against the stored scan and the settings list. Apps loads each app's
stored scan and checked mapping once.

It also holds reap's settings list, reap/data/settings.json (docs/topics/settings.md#how-a-setting-is-defined),
and the closed vocabularies the settings and the mappings use, and each model's controller facts in
reap/data/models/<profile>.json (docs/topics/devices.md#controllers), a closed schema written like the stored scan.
The folder table in reap/data/folders.json, each system id's folder under the ROM folder, and each core's stored facts
in reap/data/cores/<core>.scan.json, its library_name, are written and refused the same way."""

from __future__ import annotations

import difflib
import json
import os
import re
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass, field
from importlib import resources
from pathlib import Path
from typing import Any

import yaml

from reap.errors import ConfigError

FORMAT = 5

KINDS = ("folder", "file")
PURPOSES = ("data", "bios", "saves", "states", "roms", "firmware")
FORMATS = ("retroarch_cfg", "ini", "xml", "yaml", "toml", "json", "preferences", "es_settings_xml", "es_gamelist_xml")
BASES = ("app_external", "private", "shared", "beside_rom", "none")  # or the name of another place
WHENS = ("always", "path_access", "key", "in_roms", "fallback")
VOLUMES = ("primary", "removable")
MOVED_BY = ("key", "picker", "preference", "first_run", "launcher")
KEPT = ("key", "private", "grant")
SCOPES = ("core", "content_folder", "game", "system")
LAYERINGS = ("stack", "first")
KEYS_FROM = ("own", "cores")  # or the name of a file place
TAKES = ("all", "per_game")  # of a source's keys: every one, or those marked per_game
TYPES = ("bool", "int", "float", "hex", "string", "path", "picker_uri", "string_set", "enum", "keyboard_key", "button", "axis", "mouse_button", "binding")
AUTODETECT = ("by_name", "by_keycode", "by_guid", "none")
VALUES_FROM = ("systems",)

# The settings and the mappings (docs/topics/settings.md). A button is a position on the handheld; a slot is
# what a mapping binds: a button, or a stick direction.
BUTTONS = ("north", "south", "east", "west", "l1", "r1", "l2", "r2", "l3", "r3", "up", "down", "left", "right", "select", "start")
SLOTS = BUTTONS + ("left_stick_up", "left_stick_down", "left_stick_left", "left_stick_right", "right_stick_up", "right_stick_down", "right_stick_left", "right_stick_right")
SETTING_TYPES = ("button", "enum", "path", "absolute_path")
ROUTES = ("file", "import", "automation", "by_hand")
ENCODERS = ("text", "keycode", "device_name", "ppsspp_binding")
FIRST_RUN = ("nothing", "tap", "pick")

# A model's controller facts (docs/topics/devices.md#controllers), in data/models/<profile>.json. An arrangement is
# one of device.controller_mode's values; labels say where A is printed: east (nintendo) or south (xbox); the
# arrangement switch is a key in one of Android's settings tables.
CONTROLLER_FORMAT = 1
ARRANGEMENTS = ("xbox", "retro")
LABELS = ("nintendo", "xbox")
SETTINGS_TABLES = ("system", "secure", "global")
SIGNS = ("+", "-")

# The folder table: each system id's folder under the ROM folder, in data/folders.json, imported from a layout file.
FOLDERS_FORMAT = 1

# A core's stored facts, in data/cores/<core>.scan.json: its library_name, read from its source by reap-scan cores.
CORE_FORMAT = 1

_PLACEHOLDERS = {
    "core": ("{library_name}",),
    "content_folder": ("{content_folder}",),
    "game": ("{game}", "{game_id}"),
    "system": ("{system}",),
}


def _check(name: str, value: Any, allowed: tuple[str, ...]) -> None:
    if value not in allowed:
        raise ValueError(f"{name} must be one of {', '.join(allowed)}, not {value!r}")


def _path(key: Any) -> tuple[str, ...]:
    if isinstance(key, str):
        return (key,)
    if isinstance(key, (list, tuple)) and key and all(isinstance(part, str) for part in key):
        return tuple(key)
    raise ValueError(f"a key is a list of names, not {key!r}")


@dataclass(frozen=True)
class Condition:
    """A key with a given value: one entry of an alternative's `if`."""

    file: str
    key: tuple[str, ...]
    is_: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "key", _path(self.key))


@dataclass(frozen=True)
class Alternative:
    """One of a place's defaults (docs/topics/scanning.md#places)."""

    base: str
    path: str | None = None
    when: str = "always"
    volume: str = "primary"
    sdk: tuple[int | None, int | None] | None = None
    if_: tuple[Condition, ...] = ()

    def __post_init__(self) -> None:
        _check("when", self.when, WHENS)
        _check("volume", self.volume, VOLUMES)
        if (self.when == "key") != bool(self.if_):
            raise ValueError("when: key needs its if conditions, and no other when takes them")
        if self.when == "in_roms" and self.base != "beside_rom":
            raise ValueError("when: in_roms is for a beside_rom alternative: the game is under the app's roms place")


@dataclass(frozen=True)
class Mover:
    """How a place can be changed (docs/topics/scanning.md#places)."""

    by: str
    file: str | None = None
    key: tuple[str, ...] | None = None
    name: str | None = None
    kept: str | None = None
    to: str | None = None
    needs: tuple[Condition, ...] = ()

    def __post_init__(self) -> None:
        _check("by", self.by, MOVED_BY)
        if self.by == "picker":
            _check("kept", self.kept, KEPT)
        elif self.kept is not None:
            raise ValueError("only a picker mover has kept")
        if self.to is not None and self.by != "first_run":
            raise ValueError("only a first_run mover has to: the one base a fixed choice leads to")
        if self.needs and self.by not in ("picker", "first_run"):
            raise ValueError("only a picker or first_run mover needs a key's value first")
        needs_key = self.by == "key" or self.kept == "key"
        if (self.file is not None, self.key is not None) != (needs_key, needs_key):
            raise ValueError(f"a {self.by} mover {'needs' if needs_key else 'takes no'} file and key")
        needs_name = self.by in ("preference", "launcher")
        if needs_name != (self.name is not None):
            raise ValueError(f"a {self.by} mover {'needs' if needs_name else 'takes no'} name")
        if self.key is not None:
            object.__setattr__(self, "key", _path(self.key))
        object.__setattr__(self, "needs", tuple(self.needs))


@dataclass(frozen=True)
class BiosFile:
    """A file a bios folder must hold: its name, and the sizes in bytes the app accepts (None: any size)."""

    name: str
    sizes: tuple[int, ...] | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("a bios file has a name")
        if self.sizes is not None:
            sizes = tuple(self.sizes)
            if not sizes or any(not isinstance(size, int) or isinstance(size, bool) or size <= 0 for size in sizes):
                raise ValueError(f"{self.name}: sizes are positive byte counts, not {self.sizes!r}")
            object.__setattr__(self, "sizes", sizes)


@dataclass(frozen=True)
class Place:
    """A folder or file the app uses and reap finds or changes (docs/topics/scanning.md#places)."""

    kind: str
    purpose: str | None = None
    format: str | None = None
    keys_from: str | None = None
    takes: str | None = None
    keeps_foreign: bool | None = None
    scope: str | None = None
    layering: str | None = None
    at: tuple[Alternative, ...] = ()
    moved_by: tuple[Mover, ...] = ()
    marker: str | None = None
    holds: tuple[BiosFile, ...] | None = None

    def __post_init__(self) -> None:
        _check("kind", self.kind, KINDS)
        for name, value, allowed in (
            ("purpose", self.purpose, PURPOSES),
            ("format", self.format, FORMATS),
            ("takes", self.takes, TAKES),
            ("scope", self.scope, SCOPES),
            ("layering", self.layering, LAYERINGS),
        ):
            if value is not None:
                _check(name, value, allowed)
        if self.keeps_foreign is not None and not isinstance(self.keeps_foreign, bool):
            raise ValueError(f"keeps_foreign must be true or false, not {self.keeps_foreign!r}")
        if self.kind == "folder" and (self.format or self.keys_from or self.scope or self.layering or self.keeps_foreign is not None):
            raise ValueError("a folder has no format, keys, keeps_foreign, scope or layering")
        if self.kind == "file" and self.purpose is not None:
            raise ValueError("a file has no purpose")
        if self.kind == "file" and (self.format is None) != (self.keys_from is None):
            raise ValueError("a config file has a format and keys_from; a picked file has neither")
        if (self.keys_from not in (None, "own")) != (self.takes is not None):
            raise ValueError("a place whose keys_from isn't own says which of its source's keys it takes, and only such a place does")
        if self.takes == "per_game" and self.scope != "game":
            raise ValueError("only a game place takes per_game keys")
        if self.keeps_foreign is not None and self.format is None:
            raise ValueError("only a config file says whether the app keeps lines it doesn't write (keeps_foreign)")
        if (self.scope is None) != (self.layering is None):
            raise ValueError("a scoped place has a layering, and only a scoped place does")
        if self.scope is not None:
            for alternative in self.at:
                if not any(mark in (alternative.path or "") for mark in _PLACEHOLDERS[self.scope]):
                    raise ValueError(f"a {self.scope} place's path holds {' or '.join(_PLACEHOLDERS[self.scope])}")
        if self.holds is not None:
            if self.kind != "folder" or self.purpose != "bios":
                raise ValueError("only a bios folder says what it holds")
            holds = tuple(self.holds)
            if not holds:
                raise ValueError("holds lists at least one file")
            names = [entry.name for entry in holds]
            if len(set(names)) != len(names):
                raise ValueError(f"holds: a file is listed twice ({', '.join(sorted({name for name in names if names.count(name) > 1}))})")
            object.__setattr__(self, "holds", holds)


@dataclass(frozen=True)
class ListRule:
    """A key that repeats with a number: the first number, and how many (a number, the count key's path, or
    None where the app writes as many as there are, numbered from `first` without gaps)."""

    first: int
    count: int | tuple[str, ...] | None

    def __post_init__(self) -> None:
        if self.count is not None and not isinstance(self.count, int):
            object.__setattr__(self, "count", _path(self.count))


@dataclass(frozen=True)
class Key:
    """One key an app has: its file place, its key path in that file, and what a value must be."""

    file: str
    key: tuple[str, ...]
    type: str
    default: str | None = None
    values: tuple[tuple[str, str | None], ...] | None = None
    values_from: str | None = None
    written_as: str | None = None
    label: str | None = None
    secret: bool = False
    saved: bool = True
    per_game: bool = False
    list_: ListRule | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "key", _path(self.key))
        _check("type", self.type, TYPES)
        if self.values_from is not None:
            _check("values_from", self.values_from, VALUES_FROM)
        if self.type == "enum":
            if (self.values is None) == (self.values_from is None):
                raise ValueError("an enum needs values or values_from, and only one of them")
        elif self.values is not None or self.values_from is not None:
            raise ValueError("only an enum has values or values_from")
        if self.values is not None:
            object.__setattr__(self, "values", tuple((str(v), label) for v, label in self.values))
        if self.written_as is not None and (self.values is None or "{value}" not in self.written_as):
            raise ValueError("written_as is a template over {value} and {label} for an enum with values")
        if (self.list_ is not None) != any("{n}" in part for part in self.key):
            raise ValueError("a list key holds {n}, and only a list key does")


@dataclass(frozen=True)
class Build:
    package: str
    flavor: str | None
    target_sdk: int | None


@dataclass(frozen=True)
class Source:
    repository: str
    release: str
    commit: str


@dataclass(frozen=True)
class Input:
    autodetect: str
    modifier: str | None

    def __post_init__(self) -> None:
        _check("autodetect", self.autodetect, AUTODETECT)


@dataclass(frozen=True)
class Command:
    """One way a frontend launches a system: its label, the emulator rule it names, that rule's packages, and
    the core file where the emulator is RetroArch."""

    label: str
    emulator: str | None = None
    packages: tuple[str, ...] = ()
    core: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "packages", tuple(self.packages))


@dataclass(frozen=True)
class System:
    """A system a frontend launches: its folder under the ROM folder, and its commands in the frontend's order,
    the first being the default."""

    folder: str
    commands: tuple[Command, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "commands", tuple(self.commands))
        labels = [command.label for command in self.commands]
        if len(set(labels)) != len(labels):
            raise ValueError(f"system {self.folder}: two commands share a label")


def key_item(file: str, key: tuple[str, ...]) -> str:
    """The `where` entry of a key."""
    return f"key {file} {'/'.join(key)}"


def place_item(name: str) -> str:
    """The `where` entry of a place."""
    return f"place {name}"


def system_item(name: str) -> str:
    """The `where` entry of a system."""
    return f"system {name}"


@dataclass(frozen=True)
class Facts:
    """What a scan finds and what the stored scan keeps: the same fields."""

    build: Build
    version: str
    places: dict[str, Place]
    input: Input | None
    keys: tuple[Key, ...]
    systems: dict[str, System] | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "keys", tuple(sorted(self.keys, key=lambda k: (k.file, k.key))))
        files = {name for name, place in self.places.items() if place.kind == "file"}
        per_game_sources = {place.keys_from for place in self.places.values() if place.takes == "per_game"}
        shared: dict[tuple[str, str | None], dict[str | None, str]] = {}
        for name, place in self.places.items():
            for alternative in place.at:
                if alternative.base not in BASES and alternative.base not in self.places:
                    raise ValueError(f"place {name}: base {alternative.base} isn't a place")
                for condition in alternative.if_:
                    if condition.file not in files:
                        raise ValueError(f"place {name}: {condition.file} isn't a file place")
                if alternative.when == "in_roms" and not any(other.purpose == "roms" for other in self.places.values()):
                    raise ValueError(f"place {name}: when in_roms, but the app has no roms place")
                if place.kind == "file" and alternative.base != "none":
                    other = shared.setdefault((alternative.base, alternative.path), {}).setdefault(place.keys_from, name)
                    if other != name:
                        raise ValueError(f"place {name}: shares {alternative.base}/{alternative.path} with {other} and takes its keys from the same source")
            for mover in place.moved_by:
                if mover.file is not None and mover.file not in files:
                    raise ValueError(f"place {name}: {mover.file} isn't a file place")
                for condition in mover.needs:
                    if condition.file not in files:
                        raise ValueError(f"place {name}: the mover's needs name {condition.file}, which isn't a file place")
                if mover.to is not None and mover.to not in BASES and mover.to not in self.places:
                    raise ValueError(f"place {name}: the first_run mover's to {mover.to} isn't a base or a place")
                if mover.to in (name, "none"):
                    raise ValueError(f"place {name}: the first_run mover's to {mover.to} isn't another place or a base with a folder")
            if place.keys_from is not None and place.keys_from not in KEYS_FROM and (place.keys_from not in files or place.keys_from == name):
                raise ValueError(f"place {name}: keys_from {place.keys_from} isn't another file place")
        seen: set[tuple[str, tuple[str, ...]]] = set()
        for key in self.keys:
            item = key_item(key.file, key.key)
            if key.file not in files:
                raise ValueError(f"{item}: {key.file} isn't a file place")
            if self.places[key.file].keys_from != "own":
                raise ValueError(f"{item}: the stored scan takes {key.file}'s keys from {self.places[key.file].keys_from}")
            if key.values_from == "systems" and self.systems is None:
                raise ValueError(f"{item}: takes its values from systems, which this app has none of")
            if key.per_game and key.file not in per_game_sources:
                raise ValueError(f"{item}: per_game, but no game place takes per_game keys from {key.file}")
            if (key.file, key.key) in seen:
                raise ValueError(f"{item}: listed twice")
            seen.add((key.file, key.key))
        marked = {key.file for key in self.keys if key.per_game}
        for name, place in self.places.items():
            if place.takes == "per_game" and place.keys_from not in marked:
                raise ValueError(f"place {name}: takes per_game keys from {place.keys_from}, which has none")


@dataclass(frozen=True)
class Scan:
    """A scanner's result: the facts, plus where each item was found (`path:line`), for the report only."""

    facts: Facts
    where: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class StoredScan:
    app: str
    source: Source
    facts: Facts


@dataclass(frozen=True)
class Reviewed:
    release: str
    commit: str
    version: str


def _values(values: Any) -> tuple[tuple[str, str], ...]:
    """A route's `values`, a map of the setting's values to the app's, as (setting value, app value) text pairs."""
    pairs = list(values.items()) if isinstance(values, dict) else list(values) if isinstance(values, (list, tuple)) else None
    if pairs is None or not all(
        isinstance(pair, tuple) and len(pair) == 2 and all(isinstance(part, (str, int, float)) for part in pair) for pair in pairs
    ):
        raise ValueError(f"values maps each of the setting's values to the app's, as text, not {values!r}")
    return tuple((text(ours), text(theirs)) for ours, theirs in pairs)


def _checked_on(value: Any) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"checked_on is the version name it was checked on, as text, not {value!r}")


@dataclass(frozen=True)
class Route:
    """How one setting reaches the app (docs/topics/scanning.md#the-two-files-for-each-app): a file reap writes
    (`file`, `key`, `encoder`), the app's own import (`file`, and `start: tap` or one `intent`), automation over
    adb (`actions`, and optionally the `check` to look for), or by hand (`where`). `values` maps the setting's
    values to the app's, as text. The import and automation shapes are provisional until the gate."""

    route: str
    file: str | None = None
    key: tuple[str, ...] | None = None
    encoder: str | None = None
    values: tuple[tuple[str, str], ...] | None = None
    where: str | None = None
    start: str | None = None
    intent: str | None = None
    actions: tuple[str, ...] = ()
    check: str | None = None

    def __post_init__(self) -> None:
        _check("route", self.route, ROUTES)
        for name in ("file", "where", "start", "intent", "check"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value):
                raise ValueError(f"{name} is non-empty text, not {value!r}")
        if not isinstance(self.actions, (list, tuple)) or not all(isinstance(action, str) and action for action in self.actions):
            raise ValueError(f"actions is a list of adb steps, as non-empty text, not {self.actions!r}")
        given = {name for name in ("file", "key", "encoder", "where", "start", "intent", "check") if getattr(self, name) is not None}
        if self.actions:
            given.add("actions")
        if self.route == "file":
            if not {"file", "key", "encoder"} <= given:
                raise ValueError("a file route needs file, key and encoder")
            if given - {"file", "key", "encoder"}:
                raise ValueError("a file route takes no where, start, intent, actions or check")
        elif self.route == "by_hand":
            if "where" not in given:
                raise ValueError("a by_hand route needs where")
            if given - {"where"}:
                raise ValueError("a by_hand route takes only where and values")
        elif self.route == "import":
            if self.file is None:
                raise ValueError("an import route needs file")
            if given - {"file", "start", "intent"}:
                raise ValueError("an import route takes only file, start, intent and values")
            if self.start not in (None, "tap") or (self.start is None) == (self.intent is None):
                raise ValueError("an import route starts with tap or with one intent")
        else:
            if not self.actions:
                raise ValueError("an automation route needs actions")
            if given - {"actions", "check"}:
                raise ValueError("an automation route takes only actions, check and values")
        if self.encoder is not None:
            _check("encoder", self.encoder, ENCODERS)
        if self.key is not None:
            object.__setattr__(self, "key", _path(self.key))
        object.__setattr__(self, "actions", tuple(self.actions))
        if self.values is not None:
            object.__setattr__(self, "values", _values(self.values))


@dataclass(frozen=True)
class FirstRun:
    """What the app's first run asks for (nothing, a tap, or a folder pick), and the version name it was checked on."""

    asks: str
    checked_on: str

    def __post_init__(self) -> None:
        _check("asks", self.asks, FIRST_RUN)
        _checked_on(self.checked_on)


@dataclass(frozen=True)
class Chords:
    """Whether the app binds two buttons to one action, and the version name that was checked on."""

    takes: bool
    checked_on: str

    def __post_init__(self) -> None:
        if not isinstance(self.takes, bool):
            raise ValueError("takes is true or false")
        _checked_on(self.checked_on)


@dataclass(frozen=True)
class DeviceKey:
    """The key an app ties its binds to the pad's name with, and its encoder."""

    key: tuple[str, ...]
    encoder: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "key", _path(self.key))
        _check("encoder", self.encoder, ENCODERS)


@dataclass(frozen=True)
class Binds:
    """Where reap writes the app's controller binds: one file, one encoder, the key path of each slot it binds, and
    the device key where the app ties its binds to the pad's name."""

    file: str
    encoder: str
    slots: dict[str, tuple[str, ...]]
    device: DeviceKey | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.file, str):
            raise ValueError(f"file is text, not {self.file!r}")
        _check("encoder", self.encoder, ENCODERS)
        if not isinstance(self.slots, dict):
            raise ValueError(f"slots maps each slot to its key path, not {self.slots!r}")
        if not self.slots:
            raise ValueError("slots lists at least one slot")
        slots: dict[str, tuple[str, ...]] = {}
        for slot, key in self.slots.items():
            _check("slot", slot, SLOTS)
            try:
                slots[slot] = _path(key)
            except ValueError as exc:
                raise ValueError(f"{slot}: {exc}") from None
        object.__setattr__(self, "slots", slots)


@dataclass(frozen=True)
class Refusal:
    """A last path segment the app treats specially, so a `data_folder` ending in it is refused, and why."""

    named: str
    why: str

    def __post_init__(self) -> None:
        if not all(isinstance(value, str) and value for value in (self.named, self.why)):
            raise ValueError("a refusal's named and why are non-empty text")


@dataclass(frozen=True)
class ByHand:
    """Every setting of the app is set by hand in the app: `where` in it, and the version name that was checked on,
    where one was. An app with no public source says this instead of routes, and needs no stored scan."""

    where: str
    checked_on: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.where, str) or not self.where:
            raise ValueError(f"where is non-empty text, not {self.where!r}")
        if self.checked_on is not None:
            _checked_on(self.checked_on)


@dataclass(frozen=True)
class Emulator:
    """Where a frontend keeps each system's emulator: a file place with one file per system, and the key in it that
    holds the label of the command the system launches with. `prefer` maps an app to the label to write where more
    than one of a system's commands launches it."""

    file: str
    key: tuple[str, ...]
    prefer: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.file, str) or not self.file:
            raise ValueError(f"file is non-empty text, not {self.file!r}")
        object.__setattr__(self, "key", _path(self.key))
        if not isinstance(self.prefer, dict) or not all(
            isinstance(app, str) and isinstance(label, str) for app, label in self.prefer.items()
        ):
            raise ValueError(f"prefer maps an app to a command's label, as text, not {self.prefer!r}")


@dataclass(frozen=True)
class Mapping:
    """An app's mapping: each setting's route, and what a maintainer decided about the app. No first_run means a
    first run that needs you; no chords, that the app takes none; no binds, that reap writes the app none. `unbound`
    is what the app writes for a button bound to nothing, which a file route writes for a button setting's `none`.
    `by_hand` says every setting is set in the app, in place of routes. `emulator`, for a frontend, is where it keeps
    each system's emulator."""

    app: str
    reviewed: Reviewed | None
    settings: dict[str, Route]
    first_run: FirstRun | None = None
    chords: Chords | None = None
    unbound: str | None = None
    binds: Binds | None = None
    refusals: tuple[Refusal, ...] = ()
    by_hand: ByHand | None = None
    emulator: Emulator | None = None

    def uses(self) -> set[tuple[str, tuple[str, ...]]]:
        """(file, key) for every key the mapping writes: each file route's, each bind slot's, the device key, and the
        emulator's."""
        used = {(route.file, route.key) for route in self.settings.values() if route.route == "file"}
        if self.binds is not None:
            used |= {(self.binds.file, key) for key in self.binds.slots.values()}
            if self.binds.device is not None:
                used.add((self.binds.file, self.binds.device.key))
        if self.emulator is not None:
            used.add((self.emulator.file, self.emulator.key))
        return used


# --- the controller facts ----------------------------------------------------------------------------


def _text_field(name: str, value: Any) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} is non-empty text, not {value!r}")


def _number(name: str, value: Any) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"{name} is a whole number, not {value!r}")


_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


@dataclass(frozen=True)
class Signal:
    """What one press of a slot sent: an Android keycode, an axis and the way it moved, or both (a trigger can)."""

    key: int | None = None
    axis: int | None = None
    sign: str | None = None

    def __post_init__(self) -> None:
        if self.key is None and self.axis is None:
            raise ValueError("a signal has a key, an axis or both")
        for name in ("key", "axis"):
            if getattr(self, name) is not None:
                _number(name, getattr(self, name))
        if self.axis is None and self.sign is not None:
            raise ValueError("only an axis has a sign")
        if self.axis is not None:
            if self.sign is None:
                raise ValueError("an axis needs a sign")
            _check("sign", self.sign, SIGNS)


@dataclass(frozen=True)
class Pad:
    """The pad as Android sees it in one arrangement: its name, vendor and product ids, and input descriptor."""

    name: str
    vendor: str
    product: str
    descriptor: str

    def __post_init__(self) -> None:
        for name in ("name", "vendor", "product", "descriptor"):
            _text_field(name, getattr(self, name))


@dataclass(frozen=True)
class Switch:
    """The vendor's controller-style switch: a key in one of Android's settings tables, and its value in each
    arrangement."""

    table: str
    key: str
    values: dict[str, str]

    def __post_init__(self) -> None:
        _check("table", self.table, SETTINGS_TABLES)
        _text_field("key", self.key)
        if not isinstance(self.values, dict) or set(self.values) != set(ARRANGEMENTS):
            raise ValueError(f"values names both arrangements, {' and '.join(ARRANGEMENTS)}, not {self.values!r}")
        for arrangement in ARRANGEMENTS:
            if not isinstance(self.values[arrangement], str):
                raise ValueError(f"values.{arrangement} is text, not {self.values[arrangement]!r}")
        object.__setattr__(self, "values", {arrangement: self.values[arrangement] for arrangement in ARRANGEMENTS})


@dataclass(frozen=True)
class Probed:
    """What the facts were probed on, which a firmware update changes: the model string, ro.build.fingerprint, the
    Android version, and the date."""

    model: str
    fingerprint: str
    android: int
    date: str

    def __post_init__(self) -> None:
        _text_field("model", self.model)
        _text_field("fingerprint", self.fingerprint)
        if not isinstance(self.android, int) or isinstance(self.android, bool) or self.android < 1:
            raise ValueError(f"android is the Android version, a whole number, not {self.android!r}")
        if not isinstance(self.date, str) or not _DATE.fullmatch(self.date):
            raise ValueError(f"date is YYYY-MM-DD, not {self.date!r}")


@dataclass(frozen=True)
class Arrangement:
    """The pad in one arrangement, and what each of the 24 slots sends: None for one the pad doesn't send."""

    pad: Pad
    slots: dict[str, Signal | None]

    def __post_init__(self) -> None:
        if not isinstance(self.slots, dict):
            raise ValueError(f"slots maps each slot to its signal, not {self.slots!r}")
        for slot in self.slots:
            _check("slot", slot, SLOTS)
        missing = [slot for slot in SLOTS if slot not in self.slots]
        if missing:
            raise ValueError(f"missing {', '.join(missing)}")
        object.__setattr__(self, "slots", {slot: self.slots[slot] for slot in SLOTS})


@dataclass(frozen=True)
class Controller:
    """A model's controller facts (docs/topics/devices.md#controllers): the built-in profile they belong to, what they
    were probed on, where the letters are printed, the arrangement switch (None on a model with one arrangement), and
    each arrangement's pad and slots. data/models/<profile>.json holds them; load_builtin attaches them to the
    profile as its `controller:` block."""

    profile: str
    probed: Probed
    labels: str
    switch: Switch | None
    arrangements: dict[str, Arrangement]

    def __post_init__(self) -> None:
        _text_field("profile", self.profile)
        _check("labels", self.labels, LABELS)
        if not isinstance(self.arrangements, dict) or not self.arrangements:
            raise ValueError("arrangements names at least one arrangement")
        names = list(self.arrangements)
        for name in names:
            try:
                _check("arrangement", name, ARRANGEMENTS)
            except ValueError as exc:
                raise ValueError(f"arrangements: {exc}") from None
        if self.switch is None and len(names) != 1:
            raise ValueError(f"arrangements: one arrangement without a switch, not {', '.join(names)}")
        if self.switch is not None and set(names) != set(self.switch.values):
            raise ValueError(f"arrangements: one for each of the switch's values, {', '.join(self.switch.values)}, not {', '.join(names)}")
        object.__setattr__(self, "arrangements", {name: self.arrangements[name] for name in ARRANGEMENTS if name in self.arrangements})


_CONTROLLER_FIELDS = ("probed", "labels", "switch", "arrangements")


def _record(data: Any, path: str, required: tuple[str, ...], optional: tuple[str, ...] = ()) -> dict[str, Any]:
    """`data`, checked to be a map holding each of `required`, any of `optional` and nothing else; a ValueError
    names `path` otherwise."""
    at = f"{path}: " if path else ""
    if not isinstance(data, dict):
        raise ValueError(f"{at}expected a map, not {data!r}")
    unknown = [str(name) for name in data if name not in required + optional]
    if unknown:
        raise ValueError(f"{at}unknown field {', '.join(unknown)}; it holds {', '.join(required + optional)}")
    missing = [name for name in required if name not in data]
    if missing:
        raise ValueError(f"{at}needs {', '.join(missing)}")
    return data


def _built(path: str, build: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
    try:
        return build(*args, **kwargs)
    except ValueError as exc:
        raise ValueError(f"{path}: {exc}") from None


def controller_from(data: Any, *, profile: str | None = None) -> Controller:
    """Controller facts from their JSON: a models file's, which carries its format and profile, or a profile's
    `controller:` block, which carries neither, so `profile` names it. The data's own profile wins. A ValueError
    names the field that's wrong."""
    if not isinstance(data, dict):
        raise ValueError(f"expected a map, not {data!r}")
    if data.get("format", CONTROLLER_FORMAT) != CONTROLLER_FORMAT:
        raise ValueError(f"format {data['format']!r} isn't {CONTROLLER_FORMAT}; accept it again")
    _record(data, "", _CONTROLLER_FIELDS, ("format", "profile"))
    profile = data.get("profile", profile)
    if profile is None:
        raise ValueError("needs profile, the name of the model profile the facts belong to")
    probed = _built("probed", Probed, **_record(data["probed"], "probed", ("model", "fingerprint", "android", "date")))
    switch = data["switch"]
    if switch is not None:
        switch = _built("switch", Switch, **_record(switch, "switch", ("table", "key", "values")))
    if not isinstance(data["arrangements"], dict):
        raise ValueError(f"arrangements: expected a map, not {data['arrangements']!r}")
    arrangements = {}
    for name, given in data["arrangements"].items():
        here = f"arrangements.{name}"
        given = _record(given, here, ("pad", "slots"))
        pad = _built(f"{here}.pad", Pad, **_record(given["pad"], f"{here}.pad", ("name", "vendor", "product", "descriptor")))
        if not isinstance(given["slots"], dict):
            raise ValueError(f"{here}.slots: expected a map, not {given['slots']!r}")
        slots = {}
        for slot, signal in given["slots"].items():
            at = f"{here}.slots.{slot}"
            slots[slot] = None if signal is None else _built(at, Signal, **_record(signal, at, (), ("key", "axis", "sign")))
        arrangements[name] = _built(f"{here}.slots", Arrangement, pad, slots)
    return Controller(profile, probed, data["labels"], switch, arrangements)


def _signal_json(s: Signal | None) -> dict[str, Any] | None:
    return None if s is None else _drop_none([("key", s.key), ("axis", s.axis), ("sign", s.sign)])


def controller_json(c: Controller) -> dict[str, Any]:
    """The facts as a profile's `controller:` block: a models file's form without its format and profile."""
    return {
        "probed": asdict(c.probed),
        "labels": c.labels,
        "switch": asdict(c.switch) if c.switch is not None else None,
        "arrangements": {
            name: {"pad": asdict(a.pad), "slots": {slot: _signal_json(signal) for slot, signal in a.slots.items()}}
            for name, a in c.arrangements.items()
        },
    }


def dump_controller(c: Controller) -> str:
    """The facts as data/models/<profile>.json holds them: format and profile, then controller_json's keys, in a fixed
    order with one slot per line in SLOTS order, so that a diff shows exactly what changed."""
    block = controller_json(c)
    arrangements: list[str] = []
    for i, (name, arrangement) in enumerate(block["arrangements"].items()):
        slots = [f"{_json(slot)}: {_json(signal)}" for slot, signal in arrangement["slots"].items()]
        arrangements += [
            f"    {_json(name)}: {{",
            f'      "pad": {_json(arrangement["pad"])},',
            '      "slots": {',
            *_lines(slots, "        "),
            "      }",
            "    }" + ("," if i < len(block["arrangements"]) - 1 else ""),
        ]
    lines = [
        "{",
        f'  "format": {CONTROLLER_FORMAT},',
        f'  "profile": {_json(c.profile)},',
        f'  "probed": {_json(block["probed"])},',
        f'  "labels": {_json(block["labels"])},',
        f'  "switch": {_json(block["switch"])},',
        '  "arrangements": {',
        *arrangements,
        "  }",
        "}",
    ]
    return "\n".join(lines) + "\n"


def save_controller(models_dir: Path, c: Controller) -> None:
    _write_atomic(Path(models_dir) / f"{c.profile}.json", dump_controller(c))


def load_controller(models_dir: Path, profile: str) -> Controller | None:
    """The facts in <models_dir>/<profile>.json, or None when there's no such file. The profile they belong to is the
    one the file names, so a probe session's facts.json reads as load_controller(folder, "facts"). A file that isn't
    exactly what dump_controller writes for its facts is refused, as load_stored refuses a hand-edited stored scan."""
    path = Path(models_dir) / f"{profile}.json"
    if not path.exists():
        return None
    try:
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)
    except (OSError, ValueError) as exc:
        raise ConfigError(f"{path}: not readable JSON ({exc})") from exc
    try:
        controller = controller_from(data)
    except ValueError as exc:
        raise ConfigError(f"{path}: {exc}") from exc
    if dump_controller(controller) != text:
        raise ConfigError(f"{path}: not exactly what accept writes, so it was edited by hand; accept it again")
    return controller


# --- the folder table --------------------------------------------------------------------------------


@dataclass(frozen=True)
class Folders:
    """The folder table: each system id's folder under the ROM folder, with the layout file it was imported from (its
    stem: `esde`) and that layout's own `reviewed` record, kept as the layout wrote it. data/folders.json holds it;
    `reap-scan folders import` writes it, and Apps.folders gives the table to the settings step."""

    layout: str
    reviewed: dict[str, Any]
    folders: dict[str, str]

    def __post_init__(self) -> None:
        _text_field("layout", self.layout)
        if not isinstance(self.reviewed, dict):
            raise ValueError(f"reviewed: expected a map, not {self.reviewed!r}")
        if not isinstance(self.folders, dict):
            raise ValueError(f"folders: expected a map, not {self.folders!r}")
        for system, folder in self.folders.items():
            if not isinstance(system, str) or not system:
                raise ValueError(f"folders: a system id is non-empty text, not {system!r}")
            if not isinstance(folder, str) or not folder:
                raise ValueError(f"folders: {system}: the folder is non-empty text, not {folder!r}")
            if "/" in folder:
                raise ValueError(f"folders: {system}: {folder} is one folder, with no /")


def dump_folders(f: Folders) -> str:
    """The table as data/folders.json holds it: format, source, then one folder per line sorted by system id, so that
    a diff shows exactly what changed."""
    folders = [f"{_json(system)}: {_json(folder)}" for system, folder in sorted(f.folders.items())]
    lines = [
        "{",
        f'  "format": {FOLDERS_FORMAT},',
        f'  "source": {_json({"layout": f.layout, "reviewed": f.reviewed})},',
        '  "folders": {',
        *_lines(folders),
        "  }",
        "}",
    ]
    return "\n".join(lines) + "\n"


def save_folders(data_dir: Path, f: Folders) -> None:
    _write_atomic(Path(data_dir) / "folders.json", dump_folders(f))


def load_folders(data_dir: Path) -> Folders | None:
    """The table in <data_dir>/folders.json, or None when there's no such file. A file that isn't exactly what
    dump_folders writes for its table is refused, as load_controller refuses a hand-edited models file."""
    path = Path(data_dir) / "folders.json"
    if not path.exists():
        return None
    try:
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)
    except (OSError, ValueError) as exc:
        raise ConfigError(f"{path}: not readable JSON ({exc})") from exc
    try:
        if not isinstance(data, dict):
            raise ValueError(f"expected a map, not {data!r}")
        if data.get("format") != FOLDERS_FORMAT:
            raise ValueError(f"format {data.get('format')!r} isn't {FOLDERS_FORMAT}; import the layout again")
        _record(data, "", ("format", "source", "folders"))
        source = _record(data["source"], "source", ("layout", "reviewed"))
        folders = Folders(source["layout"], source["reviewed"], data["folders"])
    except ValueError as exc:
        raise ConfigError(f"{path}: {exc}") from exc
    if dump_folders(folders) != text:
        raise ConfigError(f"{path}: not exactly what import writes, so it was edited by hand; import the layout again")
    return folders


# --- the core facts ----------------------------------------------------------------------------------


@dataclass(frozen=True)
class CoreSource:
    """Where a core's facts were read: its repository, the branch the libretro buildbot builds it from (cores have no
    releases), and the branch's head when it was read."""

    repository: str
    branch: str
    commit: str

    def __post_init__(self) -> None:
        for name in ("repository", "branch", "commit"):
            _text_field(f"source.{name}", getattr(self, name))


@dataclass(frozen=True)
class StoredCore:
    """A core's stored facts: its library_name, which RetroArch names the core's config, remap and options folders
    after, read from retro_get_system_info. `options` is reserved for the core's options, which aren't read yet, so it
    is None: the plan that reads them bumps CORE_FORMAT and fills it. `reap-scan cores accept` writes it, and
    Apps.core gives it to the settings step."""

    core: str
    source: CoreSource
    library_name: str
    options: None = None

    def __post_init__(self) -> None:
        _text_field("core", self.core)
        _text_field("library_name", self.library_name)
        if self.options is not None:
            raise ValueError(f"options is null until core options are read, not {self.options!r}")


def dump_core(s: StoredCore) -> str:
    """The facts as data/cores/<core>.scan.json holds them: format, core, source, library_name, options."""
    source = {"repository": s.source.repository, "branch": s.source.branch, "commit": s.source.commit}
    lines = [
        "{",
        f'  "format": {CORE_FORMAT},',
        f'  "core": {_json(s.core)},',
        f'  "source": {_json(source)},',
        f'  "library_name": {_json(s.library_name)},',
        f'  "options": {_json(s.options)}',
        "}",
    ]
    return "\n".join(lines) + "\n"


def save_core(cores_dir: Path, s: StoredCore) -> None:
    _write_atomic(Path(cores_dir) / f"{s.core}.scan.json", dump_core(s))


def load_core(cores_dir: Path, core: str) -> StoredCore | None:
    """The facts in <cores_dir>/<core>.scan.json, or None when there's no such file. A file in another format, for
    another core, or not exactly what dump_core writes for its facts is refused, as load_stored refuses a stored scan."""
    path = Path(cores_dir) / f"{core}.scan.json"
    if not path.exists():
        return None
    try:
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)
    except (OSError, ValueError) as exc:
        raise ConfigError(f"{path}: not readable JSON ({exc})") from exc
    try:
        if not isinstance(data, dict):
            raise ValueError(f"expected a map, not {data!r}")
        if data.get("format") != CORE_FORMAT:
            raise ValueError(f"format {data.get('format')!r} isn't {CORE_FORMAT}; accept the core again")
        _record(data, "", ("format", "core", "source", "library_name", "options"))
        source = CoreSource(**_record(data["source"], "source", ("repository", "branch", "commit")))
        stored = StoredCore(data["core"], source, data["library_name"], data["options"])
    except ValueError as exc:
        raise ConfigError(f"{path}: {exc}") from exc
    if stored.core != core:
        raise ConfigError(f"{path}: it holds {stored.core}'s facts, not {core}'s")
    if dump_core(stored) != text:
        raise ConfigError(f"{path}: not exactly what accept writes, so it was edited by hand; accept the core again")
    return stored


def data_dir() -> Path:
    """reap/data in the installed package: src/reap/data in a development checkout."""
    return Path(str(resources.files("reap") / "data"))


# --- the settings list -------------------------------------------------------------------------------


def text(value: Any) -> str:
    """A YAML scalar as reap writes it: a bool as true or false, anything else as str gives it."""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


# Added to a refusal of a value YAML retyped (config/user.py keeps YAML 1.1's bools and ints), which would
# otherwise contradict what the user typed: `frameskip_mode: off` arrives as False.
_QUOTE_IT = "; YAML reads an unquoted off/on/yes/no as true/false (and 0x1F or 808080 as a number), so quote it"


@dataclass(frozen=True)
class Setting:
    """One of reap's settings: its name, group.name; its value type; and, for an enum, its values as text."""

    name: str
    type: str
    values: tuple[str, ...] | None = None

    def __post_init__(self) -> None:
        _check("type", self.type, SETTING_TYPES)
        if (self.type == "enum") != (self.values is not None):
            raise ValueError("an enum needs values, and only an enum does")
        parts = self.name.split(".") if isinstance(self.name, str) else []
        if len(parts) != 2 or not all(parts):
            raise ValueError(f"a setting's name is group.name, not {self.name!r}")
        if self.values is not None:
            if not isinstance(self.values, (list, tuple)) or not self.values or not all(isinstance(v, (str, int, float)) for v in self.values):
                raise ValueError(f"an enum's values are a list of one or more values, not {self.values!r}")
            object.__setattr__(self, "values", tuple(text(v) for v in self.values))

    @property
    def device_wide(self) -> bool:
        """A device.* setting applies to the whole handheld: it has no per-app, per-core or per-system override."""
        return self.name.startswith("device.")

    @property
    def group(self) -> str:
        return self.name.split(".")[0]

    @property
    def leaf(self) -> str:
        return self.name.split(".")[1]

    def check(self, value: Any) -> str | None:
        """What is wrong with a value for this setting, or None when it fits."""
        if self.type == "button":
            if value == "none" or value in BUTTONS:
                return None
            return f"expected a button ({', '.join(BUTTONS)}) or none, not {value!r}"
        if self.type == "enum":
            if isinstance(value, (str, int, float)) and text(value) in self.values:
                return None
            quote = _QUOTE_IT if isinstance(value, (bool, int, float)) else ""
            return f"expected one of {', '.join(self.values)}, not {value!r}{quote}"
        if self.type == "absolute_path":
            if isinstance(value, str) and value.startswith("/"):
                return None
            return "expected an absolute path, starting with /"
        if isinstance(value, str) and value:
            return None
        return "expected a path on the device, as text"


def _refuse_repeats(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """json's object_pairs_hook: a JSON object, refused when it names a key twice."""
    data: dict[str, Any] = {}
    for name, value in pairs:
        if name in data:
            raise ValueError(f"`{name}` is listed twice")
        data[name] = value
    return data


def load_settings(path: Path | None = None) -> dict[str, Setting]:
    """The settings list, by name: the shipped data/settings.json, or the file at `path`. Anything but a map of
    `name: {type, values?}` is a ConfigError naming the file."""
    path = Path(path) if path is not None else data_dir() / "settings.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_refuse_repeats)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:  # the last two are ValueErrors: caught first
        raise ConfigError(f"{path}: not readable JSON ({exc})") from exc
    except ValueError as exc:  # _refuse_repeats
        raise ConfigError(f"{path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: not a map of settings")
    settings: dict[str, Setting] = {}
    for name, entry in data.items():
        try:
            if not isinstance(entry, dict) or "type" not in entry:
                raise ValueError("a setting is a map of its type and, for an enum, its values")
            extra = sorted(set(entry) - {"type", "values"})
            if extra:
                raise ValueError(f"a setting holds only type and values, not {', '.join(extra)}")
            settings[name] = Setting(name, entry["type"], entry.get("values"))
        except ValueError as exc:
            raise ConfigError(f"{path}: {name}: {exc}") from exc
    return settings


# --- writing -----------------------------------------------------------------------------------------


def _drop_none(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    return {name: value for name, value in pairs if value is not None}


def _condition_json(c: Condition) -> dict[str, Any]:
    return {"file": c.file, "key": list(c.key), "is": c.is_}


def _alternative_json(a: Alternative) -> dict[str, Any]:
    return _drop_none(
        [
            ("base", a.base),
            ("path", a.path),
            ("when", a.when),
            ("if", [_condition_json(c) for c in a.if_] if a.if_ else None),
            ("volume", a.volume if a.volume != "primary" else None),
            ("sdk", list(a.sdk) if a.sdk else None),
        ]
    )


def _mover_json(c: Mover) -> dict[str, Any]:
    return _drop_none(
        [
            ("by", c.by),
            ("file", c.file),
            ("key", list(c.key) if c.key else None),
            ("name", c.name),
            ("kept", c.kept),
            ("to", c.to),
            ("needs", [_condition_json(n) for n in c.needs] if c.needs else None),
        ]
    )


def _bios_file_json(h: BiosFile) -> dict[str, Any]:
    return _drop_none([("name", h.name), ("sizes", list(h.sizes) if h.sizes is not None else None)])


def place_json(p: Place) -> dict[str, Any]:
    return _drop_none(
        [
            ("kind", p.kind),
            ("purpose", p.purpose),
            ("format", p.format),
            ("keys_from", p.keys_from),
            ("takes", p.takes),
            ("keeps_foreign", p.keeps_foreign),
            ("scope", p.scope),
            ("layering", p.layering),
            ("at", [_alternative_json(a) for a in p.at]),
            ("moved_by", [_mover_json(c) for c in p.moved_by]),
            ("marker", p.marker),
            ("holds", [_bios_file_json(h) for h in p.holds] if p.holds is not None else None),
        ]
    )


def key_json(k: Key) -> dict[str, Any]:
    return _drop_none(
        [
            ("file", k.file),
            ("key", list(k.key)),
            ("type", k.type),
            ("default", k.default),
            ("values", [_drop_none([("value", v), ("label", label)]) for v, label in k.values] if k.values is not None else None),
            ("values_from", k.values_from),
            ("written_as", k.written_as),
            ("label", k.label),
            ("secret", True if k.secret else None),
            ("saved", False if not k.saved else None),
            ("per_game", True if k.per_game else None),
            ("list", {"first": k.list_.first, "count": k.list_.count if isinstance(k.list_.count, int) or k.list_.count is None else list(k.list_.count)} if k.list_ else None),
        ]
    )


def command_json(c: Command) -> dict[str, Any]:
    return _drop_none([("label", c.label), ("emulator", c.emulator), ("packages", list(c.packages) if c.packages else None), ("core", c.core)])


def system_json(s: System) -> dict[str, Any]:
    return {"folder": s.folder, "commands": [command_json(c) for c in s.commands]}


def input_json(i: Input) -> dict[str, Any]:
    return {"autodetect": i.autodetect, "modifier": i.modifier}


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def _lines(items: list[str], indent: str = "    ") -> list[str]:
    return [f"{indent}{item}{',' if i < len(items) - 1 else ''}" for i, item in enumerate(items)]


def dump_stored(stored: StoredScan) -> str:
    """The stored scan as text, in a fixed order with one place, one system and one key per line, so that a
    diff shows exactly what changed."""
    facts = stored.facts
    build = {"package": facts.build.package, "flavor": facts.build.flavor, "target_sdk": facts.build.target_sdk}
    source = {"repository": stored.source.repository, "release": stored.source.release, "commit": stored.source.commit}
    input = input_json(facts.input) if facts.input else None
    places = [f"{_json(name)}: {_json(place_json(place))}" for name, place in sorted(facts.places.items())]
    keys = [_json(key_json(k)) for k in sorted(facts.keys, key=lambda k: (k.file, k.key))]
    if facts.systems is None:
        systems = ['  "systems": null,']
    else:
        systems = ['  "systems": {', *_lines([f"{_json(name)}: {_json(system_json(system))}" for name, system in sorted(facts.systems.items())]), "  },"]
    lines = [
        "{",
        f'  "format": {FORMAT},',
        f'  "app": {_json(stored.app)},',
        f'  "build": {_json(build)},',
        f'  "source": {_json(source)},',
        f'  "version": {_json(facts.version)},',
        '  "places": {',
        *_lines(places),
        "  },",
        f'  "input": {_json(input)},',
        *systems,
        '  "keys": [',
        *_lines(keys),
        "  ]",
        "}",
    ]
    return "\n".join(lines) + "\n"


def _write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def save_stored(apps_dir: Path, stored: StoredScan) -> None:
    _write_atomic(Path(apps_dir) / f"{stored.app}.scan.json", dump_stored(stored))


# --- reading -----------------------------------------------------------------------------------------


def _condition_from(data: dict[str, Any]) -> Condition:
    return Condition(data["file"], tuple(data["key"]), data["is"])


def _alternative_from(data: dict[str, Any]) -> Alternative:
    data = dict(data)
    conditions = tuple(_condition_from(c) for c in data.pop("if", []))
    sdk = data.pop("sdk", None)
    return Alternative(**data, sdk=tuple(sdk) if sdk else None, if_=conditions)


def _mover_from(data: dict[str, Any]) -> Mover:
    data = dict(data)
    key = data.pop("key", None)
    needs = tuple(_condition_from(c) for c in data.pop("needs", []))
    return Mover(**data, key=tuple(key) if key else None, needs=needs)


def _bios_file_from(data: dict[str, Any]) -> BiosFile:
    return BiosFile(data["name"], tuple(data["sizes"]) if "sizes" in data else None)


def _place_from(data: dict[str, Any]) -> Place:
    data = dict(data)
    at = tuple(_alternative_from(a) for a in data.pop("at", []))
    moved_by = tuple(_mover_from(c) for c in data.pop("moved_by", []))
    holds = data.pop("holds", None)
    return Place(**data, at=at, moved_by=moved_by, holds=tuple(_bios_file_from(h) for h in holds) if holds is not None else None)


def _key_from(data: dict[str, Any]) -> Key:
    data = dict(data)
    values = data.pop("values", None)
    rule = data.pop("list", None)
    count = rule["count"] if rule else None
    return Key(
        **{k: v for k, v in data.items() if k != "key"},
        key=tuple(data["key"]),
        values=tuple((v["value"], v.get("label")) for v in values) if values is not None else None,
        list_=ListRule(rule["first"], count if isinstance(count, int) or count is None else tuple(count)) if rule else None,
    )


def _command_from(data: dict[str, Any]) -> Command:
    return Command(data["label"], data.get("emulator"), tuple(data.get("packages", [])), data.get("core"))


def _system_from(data: dict[str, Any]) -> System:
    return System(data["folder"], tuple(_command_from(c) for c in data["commands"]))


def load_stored(apps_dir: Path, app: str) -> StoredScan | None:
    """The stored scan, or None when the app has none. A file that isn't exactly what `accept` writes is refused."""
    path = Path(apps_dir) / f"{app}.scan.json"
    if not path.exists():
        return None
    try:
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)
        if data.get("format") != FORMAT:
            raise ConfigError(f"{path}: stored scan format {data.get('format')!r}, not {FORMAT}; accept the app again")
        facts = Facts(
            Build(**data["build"]),
            data["version"],
            {name: _place_from(place) for name, place in data["places"].items()},
            Input(**data["input"]) if data["input"] is not None else None,
            tuple(_key_from(k) for k in data["keys"]),
            {name: _system_from(system) for name, system in data["systems"].items()} if data["systems"] is not None else None,
        )
        stored = StoredScan(data["app"], Source(**data["source"]), facts)
    except ConfigError:
        raise
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise ConfigError(f"{path}: not a readable stored scan ({exc})") from exc
    if stored.app != app:
        raise ConfigError(f"{path}: it is {stored.app}'s stored scan, not {app}'s")
    if dump_stored(stored) != text:
        raise ConfigError(f"{path}: not exactly what accept writes, so it was edited by hand; accept the app again")
    return stored


def _read_mapping(path: Path) -> tuple[str, dict[str, Any]]:
    """The mapping's text and what it parses to. Each way it can be unreadable is a ConfigError naming the file."""
    try:
        text = path.read_text(encoding="utf-8")
        data = yaml.safe_load(text) or {}
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:
        raise ConfigError(f"{path}: not readable YAML ({exc})") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: not a mapping")
    return text, data


_MAPPING_BLOCKS = (
    "reviewed", "first_run", "chords", "unbound", "binds", "data_folder", "by_hand", "emulator", "settings",
)


def _map(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError(f"expected a map, not {data!r}")
    return data


def _binds_from(data: Any) -> Binds:
    data = dict(_map(data))
    device = data.pop("device", None)
    if device is not None:
        try:
            device = DeviceKey(**_map(device))
        except (ValueError, TypeError) as exc:
            raise ValueError(f"device: {exc}") from None
    return Binds(**data, device=device)


def _unbound(data: Any) -> str:
    if not isinstance(data, str):
        raise ValueError(f"what the app writes for a button bound to nothing is text, not {data!r}")
    return data


def _refusals_from(data: Any) -> tuple[Refusal, ...]:
    if not isinstance(data, dict) or set(data) != {"refuse"} or not isinstance(data["refuse"], list):
        raise ValueError("takes only refuse, a list of refusals")
    refusals = []
    for entry in data["refuse"]:
        # checked here: a missing field would be the dataclass's TypeError, which doesn't say what a refusal holds
        if not isinstance(entry, dict) or set(entry) != {"named", "why"}:
            raise ValueError("each refusal has named and why")
        refusals.append(Refusal(entry["named"], entry["why"]))
    return tuple(refusals)


def _block(path: Path, block: str, build: Callable[[Any], Any], data: Any) -> Any:
    """One block of the mapping, built; a shape error is a ConfigError naming the file and the block."""
    try:
        return build(data)
    except (ValueError, TypeError) as exc:
        raise ConfigError(f"{path}: {block}: {exc}") from exc


def load_mapping(apps_dir: Path, app: str) -> Mapping | None:
    """The app's mapping, or None when it has none. Only its shape is checked here; what it names is checked
    against the stored scan and the settings list by check_mapping."""
    path = Path(apps_dir) / f"{app}.yaml"
    if not path.exists():
        return None
    _text, data = _read_mapping(path)
    unknown = sorted(str(name) for name in data if name not in _MAPPING_BLOCKS)
    if unknown:
        raise ConfigError(f"{path}: unknown key `{unknown[0]}`{_hint(unknown[0], _MAPPING_BLOCKS)}")
    reviewed = None
    if data.get("reviewed") is not None:
        r = data["reviewed"]
        if not isinstance(r, dict) or set(r) != {"release", "commit", "version"} or not all(isinstance(v, str) for v in r.values()):
            raise ConfigError(f"{path}: reviewed needs release, commit and version, as text, and nothing else")
        reviewed = Reviewed(r["release"], r["commit"], r["version"])
    settings = data.get("settings") or {}
    if not isinstance(settings, dict) or not all(isinstance(route, dict) for route in settings.values()):
        raise ConfigError(f"{path}: settings must map each setting to its route")
    routes: dict[str, Route] = {}
    for name, route in settings.items():
        if route.get("route") == "file":
            try:
                if not isinstance(route.get("file"), str):
                    raise ValueError
                _path(route.get("key"))
            except ValueError:
                raise ConfigError(f"{path}: settings.{name}: a file route needs file and key") from None
        routes[name] = _block(path, f"settings.{name}", lambda fields: Route(**fields), route)

    def block(name: str, build: Callable[[Any], Any]) -> Any:
        return None if data.get(name) is None else _block(path, name, build, data[name])

    return Mapping(
        app,
        reviewed,
        routes,
        first_run=block("first_run", lambda d: FirstRun(**_map(d))),
        chords=block("chords", lambda d: Chords(**_map(d))),
        unbound=block("unbound", _unbound),
        binds=block("binds", _binds_from),
        refusals=block("data_folder", _refusals_from) or (),
        by_hand=block("by_hand", lambda d: ByHand(**_map(d))),
        emulator=block("emulator", lambda d: Emulator(**_map(d))),
    )


# The flow value is group 1. A bare `reviewed:`, or one followed only by a comment, starts block style.
_REVIEWED = re.compile(r"^reviewed:[ \t]*(?:([^\s#].*)|#.*)?$", re.MULTILINE)


def save_reviewed(apps_dir: Path, app: str, reviewed: Reviewed) -> None:
    """Write the `reviewed` line and nothing else: comments and every other line of the mapping stay as they
    are. A new mapping starts with no routes.

    The regex only finds the line. The new text is parsed before it is written, and it is written only when
    it gives the new `reviewed` and every other top-level value as before, so a `reviewed` the line finder
    misreads (wrapped over lines, or a key spelled another way) is refused and the file is left as it was."""
    path = Path(apps_dir) / f"{app}.yaml"
    wanted = {"release": reviewed.release, "commit": reviewed.commit, "version": reviewed.version}
    line = "reviewed: " + json.dumps(wanted)
    if not path.exists():
        _write_atomic(path, f"# {app}'s mapping (docs/topics/scanning.md#the-two-files-for-each-app).\n{line}\nsettings: {{}}\n")
        return
    text, old = _read_mapping(path)
    match = _REVIEWED.search(text)
    if match is None:
        text = line + "\n" + text
    elif match.group(1) is None:
        raise ConfigError(f"{path}: keep reviewed on one line, as {{release: ..., commit: ..., version: ...}}")
    else:
        text = text[: match.start()] + line + text[match.end() :]
    try:
        new = yaml.safe_load(text) or {}
    except yaml.YAMLError:
        new = None
    others = {name: value for name, value in old.items() if name != "reviewed"}
    if (
        not isinstance(new, dict)
        or new.get("reviewed") != wanted
        or {name: value for name, value in new.items() if name != "reviewed"} != others
    ):
        raise ConfigError(f"{path}: can't rewrite reviewed in place; write it as one line, reviewed: {{release: ..., commit: ..., version: ...}}")
    _write_atomic(path, text)


# --- what a mapping names, against the stored scan ---------------------------------------------------


def own_files(facts: Facts) -> dict[str, Place]:
    """The file places that hold their own keys: the files a mapping line can name."""
    return {name: place for name, place in facts.places.items() if place.kind == "file" and place.keys_from == "own"}


def raw_files(facts: Facts) -> dict[str, Place]:
    """The own-keys files with no per-core, per-folder, per-game or per-system scope: the files a raw key can name."""
    return {name: place for name, place in own_files(facts).items() if place.scope is None}


def data_folder_moves(facts: Facts) -> bool:
    """Whether the app's data folder can be moved by something other than a launcher."""
    return any(place.purpose == "data" and any(mover.by != "launcher" for mover in place.moved_by) for place in facts.places.values())


def _numbered(part: str, given: Any) -> bool:
    """Whether `given` is a list key's part with a number in place of its {n}."""
    pattern = "[0-9]+".join(re.escape(piece) for piece in part.split("{n}"))
    return isinstance(given, str) and re.fullmatch(pattern, given) is not None


def find_key(facts: Facts, file: str, key: tuple[str, ...]) -> Key | None:
    """The stored key at `key` in `file`: the one with that key path, or else a list key whose {n} part has a
    number there (General/ISOPath3 finds General/ISOPath{n})."""
    key = tuple(key)
    listed = None
    for stored in facts.keys:
        if stored.file != file or len(stored.key) != len(key):
            continue
        if stored.key == key:
            return stored
        if listed is None and stored.list_ is not None and all(
            ours == given or ("{n}" in ours and _numbered(ours, given)) for ours, given in zip(stored.key, key)
        ):
            listed = stored
    return listed


_HEX = re.compile(r"^(0x)?[0-9A-Fa-f]+$")
_LINE_FORMATS = ("retroarch_cfg", "ini", "es_settings_xml", "es_gamelist_xml")  # reap's handler keeps one key per line in each


def check_raw_value(key: Key, value: Any, format: str | None = None) -> str | None:
    """What is wrong with a raw key's value for the stored key's type, or None when it fits: a YAML bool for a bool,
    a whole number for an int, a number for a float, one of an enum's values (compared as text), hex digits as text
    for a hex, a list of text for a string_set (empty allowed), and a scalar for every other type, which reap
    writes as text. In a file whose `format` keeps one key per line, text holds no line break."""
    if format in _LINE_FORMATS and isinstance(value, str) and ("\n" in value or "\r" in value):
        return "a value on a line format can't hold a line break"
    if key.type == "bool":
        return None if isinstance(value, bool) else "expected true or false"
    if key.type == "int":
        return None if isinstance(value, int) and not isinstance(value, bool) else "expected a whole number"
    if key.type == "float":
        return None if isinstance(value, (int, float)) and not isinstance(value, bool) else "expected a number"
    if key.type == "enum" and key.values is not None:
        allowed = [v for v, _label in key.values]
        if isinstance(value, (str, int, float)) and text(value) in allowed:
            return None
        return f"expected one of {', '.join(allowed)}, not {value!r}" + (_QUOTE_IT if isinstance(value, bool) else "")
    if key.type == "hex":
        if isinstance(value, str) and _HEX.fullmatch(value):
            return None
        return "expected hexadecimal digits" + (_QUOTE_IT if isinstance(value, int) and not isinstance(value, bool) else "")
    if key.type == "string_set":
        return None if isinstance(value, list) and all(isinstance(item, str) for item in value) else "expected a list of text"
    return None if isinstance(value, (str, int, float)) else "expected text"


def _hint(word: str, choices: Iterable[str]) -> str:
    """The closest choice, as reap.config's validation hints it."""
    close = difflib.get_close_matches(str(word), list(choices), n=1, cutoff=0.6)
    return f" (did you mean `{close[0]}`?)" if close else ""


def check_mapping(mapping: Mapping, stored: StoredScan | None, settings: dict[str, Setting]) -> None:
    """Check what the mapping names against the app's stored scan and the settings list: every setting, file and
    key it names exists, and its values fit the setting. Every problem is listed in one ConfigError."""
    problems: list[str] = []
    names_more = bool(mapping.settings or mapping.binds is not None or mapping.unbound is not None)
    if mapping.by_hand is not None and names_more:
        problems.append("by_hand: every setting is set in the app, so the mapping takes no settings, binds or unbound")
    if mapping.by_hand is not None and mapping.emulator is not None:
        problems.append("emulator: a by_hand mapping takes no emulator block")
    if stored is None:
        if mapping.by_hand is None or names_more or mapping.refusals:
            problems.append("no stored scan to check the mapping against; without one a mapping says by_hand and nothing that names a file or key")
    else:
        facts = stored.facts
        own = own_files(facts)

        def key_problem(file: str, key: tuple[str, ...]) -> str | None:
            found = find_key(facts, file, key)
            if found is not None and found.key == tuple(key):
                return None
            if found is not None:  # an entry of a list key: uses() would give the scan's Broken check a path it never matches
                return f"name a list key as stored, {'/'.join(found.key)}"
            named = "/".join(key)
            return f"{file} has no key {named}{_hint(named, ['/'.join(k.key) for k in facts.keys if k.file == file])}"

        def scoped_problem(file: str) -> str | None:
            """A route names one file; a scoped place has a file per scope value, which locate needs to be told."""
            scope = own[file].scope
            return f"{file} is a per-{scope} file; a route names an unscoped file" if scope is not None else None

        if mapping.binds is not None:
            binds = mapping.binds
            if binds.file not in own:
                problems.append(f"binds: {binds.file} isn't a file place with its own keys")
            elif problem := scoped_problem(binds.file):
                problems.append(f"binds: {problem}")
            else:
                keys = [(f"binds.{slot}", key) for slot, key in binds.slots.items()]
                if binds.device is not None:
                    keys.append(("binds.device", binds.device.key))
                problems.extend(f"{here}: {problem}" for here, key in keys if (problem := key_problem(binds.file, key)))
        if mapping.refusals and not data_folder_moves(facts):
            problems.append("data_folder: this app's data folder can't move")
        if mapping.emulator is not None:
            emulator = mapping.emulator
            named = "/".join(emulator.key)
            if facts.systems is None:
                problems.append("emulator: this app lists no systems")
            if emulator.file not in own or own[emulator.file].scope != "system":
                problems.append(f"emulator: {emulator.file} isn't a file place with its own keys and scope system")
            elif problem := key_problem(emulator.file, emulator.key):
                problems.append(f"emulator: {problem}")
            elif find_key(facts, emulator.file, emulator.key).values_from != "systems":
                problems.append(f"emulator: {named} doesn't take its values from systems")
            # whether the command launches that app is the step's to check, where the app's package is known
            labels = {command.label for system in (facts.systems or {}).values() for command in system.commands}
            for app, label in emulator.prefer.items():
                if label not in labels:
                    problems.append(f"emulator.prefer.{app}: no command of any system is labelled {label}")
        # a file route writes a button setting's `none` as the mapping's `unbound`, so the two go together
        writes_buttons = any(
            route.route == "file" and (setting := settings.get(name)) is not None and setting.type == "button"
            for name, route in mapping.settings.items()
        )
        if writes_buttons and mapping.unbound is None:
            problems.append("unbound: a file route for a button setting needs what the app writes for a button bound to nothing")
        if mapping.unbound is not None and not writes_buttons:
            problems.append("unbound: no file route writes a button setting")
        for name, route in mapping.settings.items():
            here = f"settings.{name}"
            setting = settings.get(name)
            if setting is None:
                problems.append(f"{here}: not a setting{_hint(name, settings)}")
                continue
            if setting.device_wide:
                problems.append(f"{here}: a device setting takes no route")
                continue
            if route.route == "file":
                if route.file not in own:
                    problems.append(f"{here}: {route.file} isn't a file place with its own keys")
                elif problem := scoped_problem(route.file):
                    problems.append(f"{here}: {problem}")
                elif problem := key_problem(route.file, route.key):
                    problems.append(f"{here}: {problem}")
                if setting.type == "enum" and route.values is None:
                    problems.append(f"{here}: an enum setting's file route needs values")
                if setting.type == "button" and route.values is not None and any(ours == "none" for ours, _theirs in route.values):
                    problems.append(f"{here}: values: unbound says how none is written")
            if route.values is not None and setting.type in ("path", "absolute_path"):
                problems.append(f"{here}: only an enum or button setting takes values")
            elif route.values is not None:
                allowed = setting.values if setting.type == "enum" else BUTTONS + ("none",)
                given = {ours for ours, _theirs in route.values}
                if unknown := sorted(given - set(allowed)):
                    problems.append(f"{here}: values: unknown {', '.join(unknown)}")
                if route.route == "file" and setting.type == "enum" and (absent := sorted(set(allowed) - given)):
                    problems.append(f"{here}: values: missing {', '.join(absent)}")
    if problems:
        raise ConfigError(f"{mapping.app}.yaml:\n  " + "\n  ".join(problems))


class Apps:
    """Each app's stored scan and checked mapping, each loaded once, on first use, from `apps_dir` (the shipped
    data/apps by default), and the folder table and each core's stored facts beside it. A mapping is checked against
    the stored scan and `settings` (the shipped settings list by default) when it is loaded; one that fails raises its
    ConfigError every time it is asked for."""

    def __init__(self, apps_dir: Path | None = None, settings: dict[str, Setting] | None = None):
        self.apps_dir = Path(apps_dir) if apps_dir is not None else data_dir() / "apps"
        self._settings = settings
        self._stored: dict[str, StoredScan | None] = {}
        self._mappings: dict[str, Mapping | None] = {}
        self._folders: dict[str, str] | None = None
        self._cores: dict[str, StoredCore | None] = {}

    @property
    def settings(self) -> dict[str, Setting]:
        if self._settings is None:
            self._settings = load_settings()
        return self._settings

    def stored(self, app: str) -> StoredScan | None:
        if app not in self._stored:
            self._stored[app] = load_stored(self.apps_dir, app)
        return self._stored[app]

    def mapping(self, app: str) -> Mapping | None:
        if app not in self._mappings:
            stored = self.stored(app)
            mapping = load_mapping(self.apps_dir, app)
            if mapping is not None:
                check_mapping(mapping, stored, self.settings)
            self._mappings[app] = mapping
        return self._mappings[app]

    def folders(self) -> dict[str, str]:
        """Each system id's folder under the ROM folder, from folders.json beside `apps_dir`; empty when there's none."""
        if self._folders is None:
            table = load_folders(self.apps_dir.parent)
            self._folders = table.folders if table is not None else {}
        return self._folders

    def core(self, core: str) -> StoredCore | None:
        """A core's stored facts, from cores/<core>.scan.json beside `apps_dir`; None when it has none."""
        if core not in self._cores:
            self._cores[core] = load_core(self.apps_dir.parent / "cores", core)
        return self._cores[core]
