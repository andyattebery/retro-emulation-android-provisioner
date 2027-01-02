"""An app's stored scan, reap/data/apps/<app>.scan.json (docs/topics/scanning.md#the-two-files-for-each-app).

The stored scan is a closed schema. Every vocabulary below is the one scanning.md lists, and a value
outside it is refused when the object is built, so a scanner can't invent one. It is written in a fixed
order, one place, one system and one key per line, and loading refuses a file that isn't byte for byte
what dump_stored writes for its facts: a hand edit that breaks that form fails at once, and one that keeps
it shows as a change in the next scan. It keeps no line numbers: a Scan carries them in `where`, for the
report only."""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from reap.appdata.common import _QUOTE_IT, _check, _drop_none, _json, _lines, _path, _write_atomic, text
from reap.appdata.native import Native, native_from, native_json
from reap.appdata.themes import Themes, dump_themes, themes_from
from reap.errors import ConfigError

FORMAT = 5

KINDS = ("folder", "file")
PURPOSES = ("data", "bios", "saves", "states", "roms", "firmware")
FORMATS = ("retroarch_cfg", "ini", "xml", "yaml", "toml", "json", "preferences", "es_settings_xml", "es_gamelist_xml", "flycast_mapping", "shader_preset", "hakux_binds", "melonds_binds")
BASES = ("app_external", "private", "shared", "beside_rom", "none")  # or the name of another place
WHENS = ("always", "path_access", "key", "in_roms", "fallback")
VOLUMES = ("primary", "removable")
MOVED_BY = ("key", "picker", "preference", "first_run", "launcher")
KEPT = ("key", "private", "grant")
SCOPES = ("core", "content_folder", "game", "system")
LAYERINGS = ("stack", "first")
KEYS_FROM = ("own", "cores", "shaders", "carried")  # or the name of a file place
HELD_AS = ("int",)  # the types, but for text, an app holds an enum's choice in
WRITTEN = ("always", "key")  # when an app writes a settings copy
READ = ("unset", "asked")  # when an app reads a settings copy: by itself while it has none of the settings, or as you ask it to
MADE = ("on_save",)  # when an app makes a file its first run doesn't: as it first saves what is in it
TAKES = ("all", "per_game")  # of a source's keys: every one, or those marked per_game
TYPES = ("bool", "int", "float", "hex", "string", "path", "picker_uri", "string_set", "enum", "keyboard_key", "button", "axis", "mouse_button", "binding")
AUTODETECT = ("by_name", "by_keycode", "by_guid", "none")
VALUES_FROM = ("systems",)

_PLACEHOLDERS = {
    "core": ("{library_name}",),
    "content_folder": ("{content_folder}",),
    "game": ("{game}", "{game_id}"),
    "system": ("{system}",),
}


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
class Carried:
    """Keys of one of the app's own files that a settings copy holds: the file, the key path there whose keys are carried
    (every key when empty), and the path they sit under in the copy."""

    file: str
    under: tuple[str, ...]
    from_: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "under", tuple(self.under))
        object.__setattr__(self, "from_", tuple(self.from_))
        for name, path in (("under", self.under), ("from", self.from_)):
            if not all(isinstance(part, str) and part for part in path):
                raise ValueError(f"{name} is a key path, not {path!r}")


@dataclass(frozen=True)
class Written:
    """When the app writes a settings copy from its own settings: always, or while keys have given values."""

    when: str
    if_: tuple[Condition, ...] = ()

    def __post_init__(self) -> None:
        _check("when", self.when, WRITTEN)
        if (self.when == "key") != bool(self.if_):
            raise ValueError("written when: key needs its if conditions, and always takes none")
        object.__setattr__(self, "if_", tuple(self.if_))


@dataclass(frozen=True)
class Read:
    """When the app reads a settings copy (docs/topics/scanning.md#places): once by itself, while it has none of its settings
    (unset), or as you ask it to (asked). Asked has `steps`, the labels to tap, in order, and, where the source gives them,
    what the app `says` once it has read the copy, for one of what it counts ({n}) and for any other number, and `confirm`, the
    button that goes on where it asks before it writes over what it has."""

    when: str
    steps: tuple[str, ...] = ()
    says: dict[str, str] | None = None
    confirm: str | None = None

    def __post_init__(self) -> None:
        _check("when", self.when, READ)
        object.__setattr__(self, "steps", tuple(self.steps))
        if not all(isinstance(step, str) and step for step in self.steps):
            raise ValueError(f"steps are labels, not {self.steps!r}")
        if (self.when == "asked") != bool(self.steps) or (self.when != "asked" and (self.says is not None or self.confirm is not None)):
            raise ValueError("read when: asked has the steps that ask, and unset has nothing more")
        if self.says is not None and (set(self.says) != {"one", "other"} or not all(isinstance(text, str) and "{n}" in text for text in self.says.values())):
            raise ValueError(f"says is a text with {{n}} for one and for any other number, not {self.says!r}")
        if self.confirm is not None and (not isinstance(self.confirm, str) or not self.confirm):
            raise ValueError(f"confirm is a button's label, not {self.confirm!r}")


@dataclass(frozen=True)
class TurnsOff:
    """A setting the app turns off by itself in an entry of a folder, and the value it then gives each one that goes `with` it
    (docs/topics/scanning.md#places)."""

    setting: str
    with_: dict[str, bool | str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not all(isinstance(name, str) and name for name in (self.setting, *self.with_)) or self.setting in self.with_:
            raise ValueError("turns_off names a setting, and others that go with it")
        if not all(isinstance(value, (bool, str)) for value in self.with_.values()):
            raise ValueError(f"what goes with it is a switch or a text, not {self.with_!r}")


@dataclass(frozen=True)
class Place:
    """A folder or file the app uses and reap finds or changes (docs/topics/scanning.md#places). `made: on_save` is for an
    own config file the app's first run doesn't make, that the app does without, and that its saves replace whole: reap may
    make it, since the file being adb's doesn't stop the app from saving."""

    kind: str
    purpose: str | None = None
    format: str | None = None
    keys_from: str | None = None
    takes: str | None = None
    keeps_foreign: bool | None = None
    made: str | None = None
    scope: str | None = None
    layering: str | None = None
    at: tuple[Alternative, ...] = ()
    moved_by: tuple[Mover, ...] = ()
    marker: str | None = None
    holds: tuple[BiosFile, ...] | None = None
    carries: tuple[Carried, ...] = ()
    written: Written | None = None
    read: Read | None = None
    turns_off: TurnsOff | None = None

    def __post_init__(self) -> None:
        _check("kind", self.kind, KINDS)
        for name, value, allowed in (
            ("purpose", self.purpose, PURPOSES),
            ("format", self.format, FORMATS),
            ("takes", self.takes, TAKES),
            ("made", self.made, MADE),
            ("scope", self.scope, SCOPES),
            ("layering", self.layering, LAYERINGS),
        ):
            if value is not None:
                _check(name, value, allowed)
        if self.keeps_foreign is not None and not isinstance(self.keeps_foreign, bool):
            raise ValueError(f"keeps_foreign must be true or false, not {self.keeps_foreign!r}")
        if self.kind == "folder" and (self.format or self.keys_from or self.scope or self.layering or self.keeps_foreign is not None):
            raise ValueError("a folder has no format, keys, keeps_foreign, scope or layering")
        if self.turns_off is not None and (self.kind != "folder" or self.purpose is not None):
            raise ValueError("only a folder of the app's own entries says what the app turns off in one")
        if self.kind == "file" and self.purpose is not None:
            raise ValueError("a file has no purpose")
        if self.kind == "file" and (self.format is None) != (self.keys_from is None):
            raise ValueError("a config file has a format and keys_from; a picked file has neither")
        if (self.keys_from == "carried") != bool(self.carries):
            raise ValueError("a copy's keys_from is carried, and only a copy says what it carries")
        if self.carries and (self.kind != "file" or self.format is None or self.scope is not None or self.takes is not None):
            raise ValueError("a copy is a file with a format, and takes no scope or takes")
        if self.written is not None and not self.carries:
            raise ValueError("only a copy says when it is written")
        if self.read is not None and not self.carries:
            raise ValueError("only a copy says when it is read")
        object.__setattr__(self, "carries", tuple(self.carries))
        if (self.keys_from not in (None, "own", "carried")) != (self.takes is not None):
            raise ValueError("a place whose keys_from isn't own says which of its source's keys it takes, and only such a place does")
        if self.takes == "per_game" and self.scope != "game":
            raise ValueError("only a game place takes per_game keys")
        if self.keeps_foreign is not None and self.format is None:
            raise ValueError("only a config file says whether the app keeps lines it doesn't write (keeps_foreign)")
        if self.made is not None and (self.kind != "file" or self.keys_from != "own" or self.scope is not None):
            raise ValueError("only an app's own config file says when the app makes it (made)")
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
    held_as: str | None = None
    scale: int | None = None
    label: str | None = None
    menu_path: tuple[str, ...] | None = None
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
        if self.held_as is not None:
            _check("held_as", self.held_as, HELD_AS)
            if self.values is None:
                raise ValueError("held_as is the type an enum's values are held in, so only an enum with values has it")
            if not all(re.fullmatch("-?[0-9]+", value) for value, _label in self.values):
                raise ValueError(f"held_as int, but a value isn't a whole number: {', '.join(value for value, _label in self.values)}")
        if self.scale is not None and (self.type not in ("int", "float") or self.label is None or not isinstance(self.scale, int) or self.scale < 2):
            raise ValueError("scale is how many of a number make one in the unit the app shows it in, for a number with a label")
        if self.menu_path is not None:
            titles = self.menu_path if isinstance(self.menu_path, (list, tuple)) else ()
            if not titles or not all(isinstance(title, str) and title for title in titles):
                raise ValueError(f"menu_path is a list of titles, not {self.menu_path!r}")
            if self.label is None:
                raise ValueError("a key with a menu_path has a label, the name it goes by there")
            object.__setattr__(self, "menu_path", tuple(titles))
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


def theme_item(name: str) -> str:
    """The `where` entry of a theme in the source."""
    return f"theme {name}"


@dataclass(frozen=True)
class Facts:
    """What a scan finds and what the stored scan keeps: the same fields. `themes` is for a frontend that has them."""

    build: Build
    version: str
    places: dict[str, Place]
    input: Input | None
    keys: tuple[Key, ...]
    systems: dict[str, System] | None = None
    native: Native | None = None
    themes: Themes | None = None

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
            for carried in place.carries:
                source = self.places.get(carried.file)
                if source is None or source.kind != "file" or source.keys_from != "own":
                    raise ValueError(f"place {name}: carries {carried.file}, which isn't a file place with its own keys")
                if carried.from_ and not any(key.file == carried.file and key.key[: len(carried.from_)] == carried.from_ for key in self.keys):
                    raise ValueError(f"place {name}: carries {carried.file}'s keys under {'/'.join(carried.from_)}, which has none")
            for condition in place.written.if_ if place.written is not None else ():
                if condition.file not in files:
                    raise ValueError(f"place {name}: written names {condition.file}, which isn't a file place")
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


# --- writing -----------------------------------------------------------------------------------------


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


def _carried_json(c: Carried) -> dict[str, Any]:
    return _drop_none([("file", c.file), ("from", list(c.from_) if c.from_ else None), ("under", list(c.under))])


def _written_json(w: Written) -> dict[str, Any]:
    return _drop_none([("when", w.when), ("if", [_condition_json(c) for c in w.if_] if w.if_ else None)])


def _read_json(r: Read) -> dict[str, Any]:
    says = {number: r.says[number] for number in ("one", "other")} if r.says is not None else None
    return _drop_none([("when", r.when), ("steps", list(r.steps) if r.steps else None), ("says", says), ("confirm", r.confirm)])


def place_json(p: Place) -> dict[str, Any]:
    return _drop_none(
        [
            ("kind", p.kind),
            ("purpose", p.purpose),
            ("format", p.format),
            ("keys_from", p.keys_from),
            ("takes", p.takes),
            ("keeps_foreign", p.keeps_foreign),
            ("made", p.made),
            ("scope", p.scope),
            ("layering", p.layering),
            ("at", [_alternative_json(a) for a in p.at]),
            ("moved_by", [_mover_json(c) for c in p.moved_by]),
            ("marker", p.marker),
            ("holds", [_bios_file_json(h) for h in p.holds] if p.holds is not None else None),
            ("carries", [_carried_json(c) for c in p.carries] if p.carries else None),
            ("written", _written_json(p.written) if p.written is not None else None),
            ("read", _read_json(p.read) if p.read is not None else None),
            ("turns_off", {"setting": p.turns_off.setting, "with": p.turns_off.with_} if p.turns_off is not None else None),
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
            ("held_as", k.held_as),
            ("scale", k.scale),
            ("label", k.label),
            ("menu_path", list(k.menu_path) if k.menu_path is not None else None),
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
        f'  "native": {_json(native_json(facts.native))},',
        *systems,
        *(dump_themes(facts.themes) if facts.themes is not None else []),
        '  "keys": [',
        *_lines(keys),
        "  ]",
        "}",
    ]
    return "\n".join(lines) + "\n"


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


def _carried_from(data: dict[str, Any]) -> Carried:
    return Carried(data["file"], tuple(data["under"]), tuple(data.get("from", ())))


def _written_from(data: dict[str, Any]) -> Written:
    return Written(data["when"], tuple(_condition_from(c) for c in data.get("if", [])))


def _read_from(data: dict[str, Any]) -> Read:
    return Read(data["when"], tuple(data.get("steps", ())), data.get("says"), data.get("confirm"))


def _place_from(data: dict[str, Any]) -> Place:
    data = dict(data)
    at = tuple(_alternative_from(a) for a in data.pop("at", []))
    moved_by = tuple(_mover_from(c) for c in data.pop("moved_by", []))
    holds = data.pop("holds", None)
    carries = tuple(_carried_from(c) for c in data.pop("carries", []))
    written, read, turns_off = data.pop("written", None), data.pop("read", None), data.pop("turns_off", None)
    return Place(
        **data, at=at, moved_by=moved_by, holds=tuple(_bios_file_from(h) for h in holds) if holds is not None else None,
        carries=carries, written=_written_from(written) if written is not None else None, read=_read_from(read) if read is not None else None,
        turns_off=TurnsOff(turns_off["setting"], turns_off["with"]) if turns_off is not None else None,
    )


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
            native_from(data["native"], "native"),
            themes_from(data["themes"]) if "themes" in data else None,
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


# --- asking the facts --------------------------------------------------------------------------------


def own_files(facts: Facts) -> dict[str, Place]:
    """The file places that hold their own keys: the files a mapping line can name."""
    return {name: place for name, place in facts.places.items() if place.kind == "file" and place.keys_from == "own"}


def raw_files(facts: Facts) -> dict[str, Place]:
    """The own-keys files with no per-core, per-folder, per-game or per-system scope: the files a raw key can name."""
    return {name: place for name, place in own_files(facts).items() if place.scope is None}


def is_private(facts: Facts, file: str) -> bool:
    """Whether a file is in the app's own storage wherever the app keeps it, so adb never reaches it."""
    return all(alternative.base == "private" for alternative in facts.places[file].at)


def data_folder_moves(facts: Facts) -> bool:
    """Whether the app's data folder can be moved by something other than a launcher."""
    return any(place.purpose == "data" and any(mover.by != "launcher" for mover in place.moved_by) for place in facts.places.values())


def you_pick(place: Place) -> bool:
    """Whether a place has no folder until you pick one in Android's picker."""
    return all(alternative.base == "none" for alternative in place.at) and any(mover.by == "picker" for mover in place.moved_by)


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


def written_copies(facts: Facts, file: str, key: tuple[str, ...]) -> list[tuple[str, tuple[str, ...]]]:
    """Each settings copy the app writes of one of its keys: the copy's place and the key's path there, in the places'
    order."""
    key = tuple(key)
    got = []
    for name, place in facts.places.items():
        if place.written is None:
            continue
        for carried in place.carries:
            if carried.file == file and key[: len(carried.from_)] == carried.from_:
                got.append((name, (*carried.under, *key[len(carried.from_):])))
    return got


# How apps spell true and false in a file. No word is in two pairs, so a key's stored default says which is its own.
_BOOL_WORDS = (("true", "false"), ("True", "False"), ("yes", "no"), ("on", "off"), ("1", "0"))


def bool_words(key: Key) -> tuple[str, str] | None:
    """How the app writes true and false in a `bool` key, by the key's stored default. None for a key of another type, or
    one whose source gives no default."""
    return next((words for words in _BOOL_WORDS if key.type == "bool" and key.default in words), None)


def spelled(key: Key, value: Any) -> str:
    """A value as the app writes it in `key`: true or false in the key's own words, and an enum's value in its
    `written_as` form, with its label. Any other as text."""
    if isinstance(value, bool):
        words = bool_words(key)
        if words is None:
            raise ValueError(f"{'/'.join(key.key)}: no stored default to spell true and false by")
        return words[0] if value else words[1]
    written = text(value)
    labels = dict(key.values or ())
    if key.written_as is None or written not in labels:
        return written
    return key.written_as.replace("{value}", written).replace("{label}", labels[written] or "")


def raw_text(facts: Facts, key: Key, value: Any) -> str:
    """A value of `apps.<app>.raw`, checked by check_raw_value, as the app writes it in `key`. True or false in a key whose
    source gives no default is spelled as most of its file's other keys are. A list of text is for a person to read: no
    file reap writes holds one."""
    if isinstance(value, list):
        return ", ".join(value)
    if isinstance(value, bool):
        if key.type != "bool":
            return spelled(key, text(value))
        if bool_words(key) is None:
            words = Counter(found for other in facts.keys if other.file == key.file and (found := bool_words(other)))
            if words:
                return words.most_common(1)[0][0][0 if value else 1]
            return text(value)
    if key.type == "hex" and not value.lower().startswith("0x") and _zero_x(facts, key):
        return f"0x{value}"
    return spelled(key, value)


def _zero_x(facts: Facts, key: Key) -> bool:
    """Whether the app writes a hex key with `0x`: by its stored default, else by its file's other hex keys."""
    if key.default is not None:
        return key.default.startswith("0x")
    return any(other.file == key.file and other.type == "hex" and (other.default or "").startswith("0x") for other in facts.keys)


def same_value(key: Key | None, one: str, other: str) -> bool:
    """Whether two texts are one value to the app: a number by what it says, since an app writes its own form of it
    (RetroArch saves 0.75 as 0.750000 and 60.0988 as 60.098801), so to six places and to what a 32-bit float tells apart;
    anything else as text."""
    if one == other or key is None or key.type not in ("int", "float", "hex"):
        return one == other
    try:
        if key.type == "float":
            return math.isclose(float(one), float(other), rel_tol=1.2e-7, abs_tol=1e-6)
        base = 16 if key.type == "hex" else 10
        return int(one, base) == int(other, base)
    except ValueError:
        return False


_FLYCAST_INPUT = re.compile(r"[0-9]+[+-]?")  # a keycode, or an axis and its way
_HEX = re.compile(r"^(0x)?[0-9A-Fa-f]+$")
# reap's handler keeps one key per line in each
_LINE_FORMATS = ("retroarch_cfg", "ini", "es_settings_xml", "es_gamelist_xml", "flycast_mapping", "shader_preset")
ONE_ACTION_FORMATS = ("flycast_mapping",)  # a file whose app gives an input one action: of two binds on it, one goes


def check_raw_value(key: Key, value: Any, format: str | None = None) -> str | None:
    """What is wrong with a raw key's value for the stored key's type, or None when it fits: a YAML bool for a bool,
    a whole number for an int, a number for a float, one of an enum's values (compared as text), hex digits as text
    for a hex, a list of text for a string_set (empty allowed), and text or a whole number for every other type, which reap
    writes as text: a value YAML read as something else has lost what you typed, and so may a whole number for an axis, whose sign
    counts. A secret's value, checked once it's looked up, is in no message. In a file whose `format` keeps one key per line, text holds no line break."""
    if format in _LINE_FORMATS and isinstance(value, str) and ("\n" in value or "\r" in value):
        return "a value on a line format can't hold a line break"
    if format == "ini" and isinstance(value, str) and value != value.strip():
        return "a value in an INI file can't start or end with a space"
    if format == "retroarch_cfg" and isinstance(value, str) and '"' in value:
        return "a value in this file can't hold a double quote"
    if format == "flycast_mapping" and isinstance(value, (str, int)) and text(value):
        inputs = text(value).split(",")
        if not all(_FLYCAST_INPUT.fullmatch(each) for each in inputs) or len(set(inputs)) != len(inputs):
            return "expected an input, such as 109 or 18+, or different ones joined by commas"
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
        given = "" if key.secret else f", not {value!r}"
        listed = ", ".join(repr(v) if "," in v or not v else v for v in allowed)
        return f"expected one of {listed}{given}" + (_QUOTE_IT if isinstance(value, bool) else "")
    if key.type == "hex":
        if isinstance(value, str) and _HEX.fullmatch(value):
            return None
        return "expected hexadecimal digits" + (_QUOTE_IT if isinstance(value, int) and not isinstance(value, bool) else "")
    if key.type == "string_set":
        return None if isinstance(value, list) and all(isinstance(item, str) for item in value) else "expected a list of text"
    if key.type == "axis" and not isinstance(value, str):
        return "expected an axis and its way as text, such as '+6': YAML reads an unquoted +6 as 6, so quote it"
    if isinstance(value, (bool, float)):
        return "expected text; YAML changes an unquoted yes, 1.10 or 12:30, so quote it"
    return None if isinstance(value, (str, int)) else "expected text"
