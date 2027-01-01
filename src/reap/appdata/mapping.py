"""An app's mapping, reap/data/apps/<app>.yaml (docs/topics/scanning.md#the-two-files-for-each-app).

The mapping is edited by people. load_mapping checks its shape, every block a closed set of fields, and
check_mapping checks what it names against the stored scan and the settings list."""

from __future__ import annotations

import difflib
import fnmatch
import json
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from reap.appdata.common import BUTTONS, SLOTS, _check, _path, _write_atomic, text
from reap.appdata.scan import Facts, Key, StoredScan, bool_words, data_folder_moves, find_key, is_private, own_files, you_pick
from reap.appdata.settings import Setting
from reap.appdata.themes import THEME_CHOICES
from reap.errors import ConfigError

ROUTES = ("file", "import", "automation", "by_hand")
ENCODERS = ("text", "keycode", "ppsspp_binding", "dolphin_expression", "flycast_binding")
FIRST_RUN = ("nothing", "tap", "pick")
BIND_ROUTES = ("file", "by_hand")  # where a binds block goes: a file reap writes, or the app's own screens
# The binds files in an app's own storage, whose values no screen of the app shows as they are (`97`, `15-,0-`).
_PRIVATE_BINDS = ("hakux_binds", "melonds_binds")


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
    adb (`actions`, and optionally the `check` to look for), or by hand (`where`). A by-hand route may name its `file` and
    `key`: its label and values then come from the stored scan, and so does the screen it's on, or `where` says that for a key
    the scan has no `menu_path` for. `values` maps the
    setting's values to the app's, as text. The import and automation shapes are provisional until the gate."""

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
            if not given & {"where", "key"}:
                raise ValueError("a by_hand route needs where, or the file and key of a setting the scan places")
            if given - {"where", "file", "key"} or ("file" in given) != ("key" in given):
                raise ValueError("a by_hand route takes only where, values, and file and key together")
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
class PadName:
    """Where the app wants its pad's name: `keys` maps each file whose buttons it takes only with the name in it to the
    key that holds it. `written_as` is the app's own form around the name, a template over `{name}`, such as Dolphin's
    `Android/1/{name}`."""

    keys: dict[str, tuple[str, ...]]
    written_as: str = "{name}"

    def __post_init__(self) -> None:
        if not isinstance(self.keys, dict) or not self.keys or not all(isinstance(file, str) and file for file in self.keys):
            raise ValueError(f"keys maps each file to the key that holds the pad's name, not {self.keys!r}")
        object.__setattr__(self, "keys", {file: _named(file, lambda key=key: _path(key)) for file, key in self.keys.items()})
        form = self.written_as
        if not isinstance(form, str) or re.findall(r"\{[^{}]*\}", form) != ["{name}"]:
            raise ValueError(f"written_as is text holding {{name}} once and no other placeholder, not {form!r}")


def _key_paths(given: Any) -> tuple[tuple[str, ...], ...]:
    """A bind slot's key paths: one, as a route's `key` is written, or a list of them, each a list."""
    if not isinstance(given, (list, tuple)) or not any(isinstance(path, (list, tuple)) for path in given):
        return (_path(given),)
    if not all(isinstance(path, (list, tuple)) for path in given):
        raise ValueError(f"a slot takes one key path or a list of key paths, each a list of names, not {given!r}")
    paths = tuple(_path(path) for path in given)
    repeated = next((path for path in paths if paths.count(path) > 1), None)
    if repeated is not None:  # one of the slot's keys pasted twice leaves the other unwritten
        raise ValueError(f"names one key twice, {'/'.join(repeated)}")
    return paths


@dataclass(frozen=True)
class Binds:
    """The app's controller binds: one file, one encoder, the key paths of each slot (a slot is given one key path or a
    list of them, and holds a tuple of them). `route` is `file`, for a file reap writes; or `by_hand`, for a file in the app's own storage, with `where` in the app they are
    set: reap then lists the layout for you, unless the app starts with it."""

    file: str
    encoder: str
    slots: dict[str, tuple[tuple[str, ...], ...]]
    route: str = "file"
    where: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.file, str):
            raise ValueError(f"file is text, not {self.file!r}")
        _check("encoder", self.encoder, ENCODERS)
        if not isinstance(self.slots, dict):
            raise ValueError(f"slots maps each slot to its key path or paths, not {self.slots!r}")
        if not self.slots:
            raise ValueError("slots lists at least one slot")
        slots: dict[str, tuple[tuple[str, ...], ...]] = {}
        for slot, key in self.slots.items():
            _check("slot", slot, SLOTS)
            try:
                slots[slot] = _key_paths(key)
            except ValueError as exc:
                raise ValueError(f"{slot}: {exc}") from None
        object.__setattr__(self, "slots", slots)
        _check("route", self.route, BIND_ROUTES)
        if self.where is not None and (not isinstance(self.where, str) or not self.where):
            raise ValueError(f"where is non-empty text, not {self.where!r}")
        if self.route == "by_hand" and self.where is None:
            raise ValueError("by-hand binds need where: where in the app they are set")
        if self.route == "file" and self.where is not None:
            raise ValueError("only by-hand binds take where")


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
class KeyRef:
    """A key of one of the app's files, by the file place and the key path."""

    file: str
    key: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.file, str) or not self.file:
            raise ValueError(f"file is non-empty text, not {self.file!r}")
        object.__setattr__(self, "key", _path(self.key))


@dataclass(frozen=True)
class Shader:
    """How the app takes a look from its own shader pack (docs/topics/scanning.md#appyaml-the-mapping): `setting`
    names the look; `switch` is the key that turns the app's shaders on; `shaders` is the folder place the pack is in;
    `unpacked` is the key that holds the build whose bundle the app last unpacked, and `unpacked_to` the one that holds
    where. The preset files are the stored scan's `shader_preset` places, taken by their scope."""

    setting: str
    switch: KeyRef
    shaders: str
    unpacked: KeyRef
    unpacked_to: KeyRef

    def __post_init__(self) -> None:
        for name in ("setting", "shaders"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value:
                raise ValueError(f"{name} is non-empty text, not {value!r}")
        for name in ("switch", "unpacked", "unpacked_to"):
            if not isinstance(getattr(self, name), KeyRef):
                raise ValueError(f"{name} names a key: {{file: …, key: […]}}")

    def keys(self) -> tuple[KeyRef, KeyRef, KeyRef]:
        return self.switch, self.unpacked, self.unpacked_to


@dataclass(frozen=True)
class ThemeKeys:
    """How a frontend is told which theme to use (docs/topics/scanning.md#appyaml-the-mapping): in `file`, the key that holds the
    theme's `name` and the one of each of its `choices`; `folders`, the places it keeps themes in, the one it prefers first;
    `copy_to`, the one of them reap copies a theme to; `describes`, the file in a theme's folder that declares its choices; and `by_hand`, where in the app you get a theme."""

    file: str
    name: tuple[str, ...]
    choices: dict[str, tuple[str, ...]]
    folders: tuple[str, ...]
    copy_to: str
    describes: str
    by_hand: str

    def __post_init__(self) -> None:
        for field in ("file", "describes", "by_hand"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value:
                raise ValueError(f"{field} is non-empty text, not {value!r}")
        if "/" in self.describes:
            raise ValueError(f"describes is a file at the top of a theme's folder, not {self.describes!r}")
        object.__setattr__(self, "name", _path(self.name))
        if not isinstance(self.choices, dict) or set(self.choices) != set(THEME_CHOICES):
            raise ValueError(f"choices gives a key for each of {', '.join(THEME_CHOICES)}, and for nothing else")
        object.__setattr__(self, "choices", {choice: _named(choice, lambda key=key: _path(key)) for choice, key in self.choices.items()})
        if not isinstance(self.folders, (list, tuple)) or not self.folders or not all(isinstance(place, str) for place in self.folders):
            raise ValueError(f"folders is a list of places, not {self.folders!r}")
        object.__setattr__(self, "folders", tuple(self.folders))
        if self.copy_to not in self.folders:
            raise ValueError(f"copy_to is one of folders, not {self.copy_to!r}")

    def keys(self) -> tuple[tuple[str, ...], ...]:
        return self.name, *self.choices.values()


def _byte_counts(name: str, value: Any) -> tuple[int, ...]:
    if not isinstance(value, (list, tuple)) or not all(type(size) is int and size > 0 for size in value):
        raise ValueError(f"{name} is a list of byte counts, not {value!r}")
    return tuple(value)


def _relative(value: Any) -> bool:
    """Whether a value is a path under a folder: text with no empty, `.` or `..` part, so no leading `/` either."""
    return isinstance(value, str) and all(part not in ("", ".", "..") for part in value.split("/"))


@dataclass(frozen=True)
class NeededFile:
    """A file that meets a system's need: its `name`, in which `*`, `?` and `[…]` are patterns (none: any name), and the
    `sizes` in bytes the emulator takes, or the `range` of them (neither: any size but 0, since an empty file is no BIOS).
    A name with no `/` is a file at the folder's top. Case doesn't matter, as it doesn't in Android's shared storage."""

    name: str = "*"
    sizes: tuple[int, ...] = ()
    range: tuple[int, ...] = ()

    def __post_init__(self) -> None:
        if not _relative(self.name):
            raise ValueError(f"name is a file's path under a folder, not {self.name!r}")
        object.__setattr__(self, "sizes", _byte_counts("sizes", self.sizes))
        object.__setattr__(self, "range", _byte_counts("range", self.range))
        if self.range and (len(self.range) != 2 or self.range[0] > self.range[1]):
            raise ValueError(f"range is the smallest size and the largest, not {list(self.range)}")
        if self.sizes and self.range:
            raise ValueError("a file has sizes or a range, not both")

    def named(self, path: str) -> bool:
        return path.count("/") == self.name.count("/") and fnmatch.fnmatchcase(path.casefold(), self.name.casefold())

    def fits(self, size: int) -> bool:
        if self.range:
            return self.range[0] <= size <= self.range[1]
        return size in self.sizes if self.sizes else size > 0


def _subfolder(name: str, value: Any) -> None:
    if value is not None and not _relative(value):
        raise ValueError(f"{name} is a folder's path under another, not {value!r}")


@dataclass(frozen=True)
class SystemFeed:
    """What one system's files are to a place: `needs`, groups of files of which each must have one for the system's
    games to start, read at `source`; `hint`, where else to get them; `from_`, the subfolder of your folder for the
    system they are in; `into`, the subfolder of the place they go in; whether a file also works in the system's ROM
    folder, or at the top of one you picked in the app (`beside_rom`); and `only_beside_rom`, the names, which may be
    patterns, of files that work nowhere else."""

    needs: tuple[tuple[NeededFile, ...], ...] = ()
    source: str | None = None
    hint: str | None = None
    from_: str | None = None
    into: str | None = None
    beside_rom: bool = False
    only_beside_rom: tuple[str, ...] | None = None

    def __post_init__(self) -> None:
        needs = tuple(tuple(group) for group in self.needs)
        if not all(needs):
            raise ValueError("needs: each group lists at least one file")
        object.__setattr__(self, "needs", needs)
        for name in ("source", "hint"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value):
                raise ValueError(f"{name} is non-empty text, not {value!r}")
        if bool(needs) != (self.source is not None):
            raise ValueError("needs and source go together: source says where the need was read")
        if self.hint is not None and not needs:
            raise ValueError("hint says where to get what a system needs, so it goes with needs")
        _subfolder("from", self.from_)
        _subfolder("into", self.into)
        if not isinstance(self.beside_rom, bool):
            raise ValueError("beside_rom is true or false")
        if self.beside_rom and (not needs or any(set("*?[/") & set(item.name) for group in needs for item in group)):
            raise ValueError("beside_rom goes with needs that name their files, with no pattern and no /")
        names = self.only_beside_rom
        if names is not None:
            if not isinstance(names, (list, tuple)) or not names or not all(_relative(name) and "/" not in name for name in names):
                raise ValueError(f"only_beside_rom is a list of file names, each with no /, not {names!r}")
            object.__setattr__(self, "only_beside_rom", tuple(names))


@dataclass(frozen=True)
class SystemFiles:
    """Whose files a system-files place takes (docs/topics/writing.md#system-files): the `systems`, or, for an app that
    loads cores, each core's systems in `cores`. `ask` says where in the app you bring them in, when only the app can;
    `also` is added to a pick."""

    systems: dict[str, SystemFeed] = field(default_factory=dict)
    cores: dict[str, dict[str, SystemFeed]] = field(default_factory=dict)
    ask: str | None = None
    also: str | None = None

    def __post_init__(self) -> None:
        if bool(self.systems) == bool(self.cores):
            raise ValueError("takes systems or cores, and one of them")
        for name in ("ask", "also"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value):
                raise ValueError(f"{name} is non-empty text, not {value!r}")
        if self.ask is not None:
            feeds = self.systems.values()
            if self.also is not None or self.cores or any(feed.into or feed.beside_rom or feed.only_beside_rom for feed in feeds):
                raise ValueError("ask leaves the copying to the app, so it takes no also, cores, into, beside_rom or"
                                 " only_beside_rom")
            for name in (item.name for feed in feeds for group in feed.needs for item in group):
                if "/" in name:
                    raise ValueError("ask is for an app that takes the top of the folder you pick, so no name in needs"
                                     f" has a /, as {name!r} does")

    def feeds(self, systems: list[tuple[str, dict]]) -> list[tuple[str, SystemFeed]]:
        """Each of `systems` (an id and its config entry) whose files the place takes: every one, for an app that loads
        cores, since its cores look in one folder."""
        if self.cores:
            return [(system, self.cores.get(spec.get("core"), {}).get(system, SystemFeed())) for system, spec in systems]
        return [(system, self.systems[system]) for system, _spec in systems if system in self.systems]


@dataclass(frozen=True)
class Mapping:
    """An app's mapping: each setting's route, and what a maintainer decided about the app. No first_run means a
    first run that needs you; no chords, that the app takes none; no binds, that reap writes the app none; no pad,
    that it takes buttons without the pad's name. `unbound` is what the app writes for a button bound to nothing, which a file route writes for a button setting's `none`.
    `by_hand` says every setting is set in the app, in place of routes. `emulator`, for a frontend, is where it keeps
    each system's emulator. `system_files` says whose files each of its system-files places takes. `shader` says how the
    app takes a look from its own shader pack, and `theme`, for a frontend with themes, how it is told which to use. `accounts` gives, for
    each account of yours the app signs in to, the key of each of its parts. `kept_on_device` are the files whose keys reap leaves once you
    changed them on the device."""

    app: str
    reviewed: Reviewed | None
    settings: dict[str, Route]
    first_run: FirstRun | None = None
    chords: Chords | None = None
    unbound: str | None = None
    binds: Binds | None = None
    pad: PadName | None = None
    refusals: tuple[Refusal, ...] = ()
    by_hand: ByHand | None = None
    emulator: Emulator | None = None
    system_files: dict[str, SystemFiles] = field(default_factory=dict)
    shader: Shader | None = None
    theme: ThemeKeys | None = None
    accounts: dict[str, dict[str, KeyRef]] = field(default_factory=dict)
    kept_on_device: tuple[str, ...] = ()

    @property
    def sets_nothing(self) -> bool:
        """Whether nothing but the review is in it, as `accept` writes a new one: reap has the app's facts, and sets none of them."""
        return self == Mapping(self.app, self.reviewed, {})

    def shows(self) -> set[tuple[str, tuple[str, ...]]]:
        """(file, key) for every key a by-hand route or a by-hand binds block sends you to."""
        shown = {(route.file, route.key) for route in self.settings.values() if route.route == "by_hand" and route.key is not None}
        if self.binds is not None and self.binds.route == "by_hand":
            shown |= {(self.binds.file, key) for keys in self.binds.slots.values() for key in keys}
        return shown

    def lays_out(self, file: str, key: tuple[str, ...]) -> bool:
        """Whether a key is a slot's of a by-hand binds block, so the layout's one line sends you to it."""
        binds = self.binds
        return binds is not None and binds.route == "by_hand" and file == binds.file and any(key in keys for keys in binds.slots.values())

    def uses(self) -> set[tuple[str, tuple[str, ...]]]:
        """(file, key) for every key the mapping writes, reads or sends you to: each file route's, each by-hand route's that
        names one, each of a bind slot's, the pad's name's, the emulator's, the shader block's three, the theme block's, and the accounts'."""
        used = {(route.file, route.key) for route in self.settings.values() if route.route == "file"} | self.shows()
        if self.binds is not None:
            used |= {(self.binds.file, key) for keys in self.binds.slots.values() for key in keys}
        if self.pad is not None:
            used |= set(self.pad.keys.items())
        if self.emulator is not None:
            used.add((self.emulator.file, self.emulator.key))
        if self.shader is not None:
            used |= {(ref.file, ref.key) for ref in self.shader.keys()}
        if self.theme is not None:
            used |= {(self.theme.file, key) for key in self.theme.keys()}
        used |= {(ref.file, ref.key) for parts in self.accounts.values() for ref in parts.values()}
        return used


# --- reading and writing -----------------------------------------------------------------------------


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
    "reviewed", "first_run", "chords", "unbound", "binds", "pad", "data_folder", "by_hand", "emulator", "system_files", "shader",
    "theme", "accounts", "kept_on_device", "settings",
)


def _map(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError(f"expected a map, not {data!r}")
    return data


def _key_ref(name: str, data: Any) -> KeyRef:
    try:
        return KeyRef(**_map(data))
    except (ValueError, TypeError) as exc:
        raise ValueError(f"{name}: {exc}") from None


def _shader_from(data: Any) -> Shader:
    data = dict(_map(data))
    refs = {name: _key_ref(name, data.pop(name)) for name in ("switch", "unpacked", "unpacked_to") if name in data}
    return Shader(**data, **refs)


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


def _named(where: str, build: Callable[[], Any]) -> Any:
    """`build()`, a shape error in it naming `where` in the block it is."""
    try:
        return build()
    except (ValueError, TypeError) as exc:
        raise ValueError(f"{where}: {exc}") from None


def _feed_from(data: Any) -> SystemFeed:
    data = dict(_map(data))
    needs = data.pop("needs", [])
    if not isinstance(needs, list) or not all(isinstance(group, list) for group in needs):
        raise ValueError("needs is a list of groups, each a list of files")
    groups = [[NeededFile(**_map(item)) for item in group] for group in needs]
    if "from_" in data:
        raise ValueError("unknown field from_")
    return SystemFeed(needs=groups, from_=data.pop("from", None), **data)


def _system_files_from(data: Any) -> dict[str, SystemFiles]:
    def feeds(where: str, systems: Any) -> dict[str, SystemFeed]:
        return {system: _named(f"{where}.{system}", lambda: _feed_from(feed)) for system, feed in _map(systems).items()}

    def place(name: str, given: Any) -> SystemFiles:
        given = dict(_map(given))
        systems = feeds(f"{name}.systems", given.pop("systems", {}))
        cores = {core: feeds(f"{name}.cores.{core}", each) for core, each in _map(given.pop("cores", {})).items()}
        return _named(name, lambda: SystemFiles(systems, cores, **given))

    return {name: place(name, given) for name, given in _map(data).items()}


def _accounts_from(data: Any) -> dict[str, dict[str, KeyRef]]:
    accounts = {name: _named(name, lambda parts=parts: _map(parts)) for name, parts in _map(data).items()}
    for name, parts in accounts.items():
        if not all(isinstance(word, str) and word for word in (name, *parts)) or not parts:
            raise ValueError(f"{name}: an account maps each of its parts, by name, to a key")
    return {name: {part: _key_ref(f"{name}.{part}", ref) for part, ref in parts.items()} for name, parts in accounts.items()}


def _files_from(data: Any) -> tuple[str, ...]:
    if not isinstance(data, list) or not data or not all(isinstance(file, str) and file for file in data):
        raise ValueError(f"expected a list of files, not {data!r}")
    if twice := next((file for file in data if data.count(file) > 1), None):
        raise ValueError(f"names {twice} twice")
    return tuple(data)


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
        binds=block("binds", lambda d: Binds(**_map(d))),
        pad=block("pad", lambda d: PadName(**_map(d))),
        refusals=block("data_folder", _refusals_from) or (),
        by_hand=block("by_hand", lambda d: ByHand(**_map(d))),
        emulator=block("emulator", lambda d: Emulator(**_map(d))),
        system_files=block("system_files", _system_files_from) or {},
        shader=block("shader", _shader_from),
        theme=block("theme", lambda d: ThemeKeys(**_map(d))),
        accounts=block("accounts", _accounts_from) or {},
        kept_on_device=block("kept_on_device", _files_from) or (),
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


def _hint(word: str, choices: Iterable[str]) -> str:
    """The closest choice, as reap.config's validation hints it."""
    close = difflib.get_close_matches(str(word), list(choices), n=1, cutoff=0.6)
    return f" (did you mean `{close[0]}`?)" if close else ""


def _held(key: Key) -> set[str] | None:
    """Every value the app's key can hold, by the stored scan: a bool's two words, an enum's values. None where the scan
    doesn't say."""
    if key.values is not None:
        return {value for value, _label in key.values}
    words = bool_words(key)
    return set(words) if words is not None else None


def _value_problems(setting: Setting, route: Route, key: Key | None) -> list[str]:
    """What is wrong with a route's `values` for its setting. A file route's are checked against its `key` too: each is one
    the key can hold, and a value of the setting's may be missing only where the key has none left for it, so the scan
    shows that the app can't take it (docs/topics/scanning.md#appyaml-the-mapping). A by-hand route's that names a key are
    too, but that one may be missing only where nothing the app calls the key's values is that word."""
    filed = route.route == "file"
    named = filed or route.key is not None
    if route.values is None:
        if named and setting.type == "enum":
            return [f"an enum setting's {'file route' if filed else 'by_hand route to a key'} needs values"]
        if filed and setting.type == "bool" and key is not None and bool_words(key) is None:
            return [f"{'/'.join(key.key)} isn't a bool key with a stored default, which says how the app spells true and false"]
        return []
    if setting.type == "number" and not setting.whole:
        return ["only a whole number takes values"]
    if setting.type == "bool" and filed:
        return ["true and false are spelled as the key's stored default is, so a file route takes no values"]
    if setting.type == "number":
        allowed = tuple(text(number) for number in range(setting.min, setting.max + 1))
    else:
        allowed = {"enum": setting.values, "button": BUTTONS + ("none",), "bool": ("true", "false")}.get(setting.type)
    if allowed is None:
        return ["only an enum, a button, a whole number or a bool setting takes values"]
    problems = []
    if filed and setting.type == "button" and any(ours == "none" for ours, _theirs in route.values):
        problems.append("values: unbound says how none is written")
    given = {ours for ours, _theirs in route.values}
    if unknown := sorted(given - set(allowed)):
        problems.append(f"values: unknown {', '.join(unknown)}")
    if not named or setting.type not in ("enum", "number"):
        return problems
    taken, held = {theirs for _ours, theirs in route.values}, _held(key) if key is not None else None
    if held is not None and (wrong := sorted(taken - held)):
        problems.append(f"values: {'/'.join(key.key)} is one of {', '.join(sorted(held))}, not {', '.join(wrong)}")
    absent = [value for value in allowed if value not in given]
    if not filed:
        words = {word.casefold() for pair in (key.values or () if key is not None else ()) for word in pair if word}
        absent = [value for value in absent if value in words]
    elif held is not None and not held - taken:
        absent = []
    if absent:
        problems.append(f"values: missing {', '.join(absent)}")
    return problems


_PRESET_SCOPES = (None, "core", "content_folder")  # the levels a look is written at: the app, a core, a system's folder


def _shader_problems(mapping: Mapping, facts: Any, own: dict, settings: dict[str, Setting], key_problem: Callable) -> list[str]:
    """What is wrong with a mapping's shader block against the stored scan and the settings list."""
    shader = mapping.shader
    problems = []
    setting = settings.get(shader.setting)
    if setting is None or setting.type != "shader":
        problems.append(f"setting: {shader.setting} isn't a setting of type shader")
    elif shader.setting in mapping.settings:
        problems.append(f"setting: {shader.setting} has a route in settings too; the block is how it reaches the app")
    kinds = {"switch": "bool", "unpacked": "int", "unpacked_to": "path"}
    for name, ref in zip(kinds, shader.keys()):
        place = own.get(ref.file)
        if place is None or place.scope is not None:
            problems.append(f"{name}: {ref.file} isn't an unscoped file place with its own keys")
        elif problem := key_problem(ref.file, ref.key):
            problems.append(f"{name}: {problem}")
        else:
            key = find_key(facts, ref.file, ref.key)
            if key.type != kinds[name]:
                problems.append(f"{name}: {'/'.join(ref.key)} is a {key.type} key, not a {kinds[name]} one")
            elif name == "switch" and bool_words(key) is None:
                problems.append(f"switch: {'/'.join(ref.key)} has no stored default, which says how the app spells true and false")
    pack = facts.places.get(shader.shaders)
    if pack is None or pack.kind != "folder" or not pack.at or any(alternative.base != "private" for alternative in pack.at):
        problems.append(f"shaders: {shader.shaders} isn't a folder place in the app's private storage")
    scopes = {place.scope for place in facts.places.values() if place.format == "shader_preset" and place.keys_from == "shaders"}
    for scope in _PRESET_SCOPES:
        if scope not in scopes:
            problems.append(f"the stored scan has no shader_preset place {'for the app itself' if scope is None else f'of scope {scope}'}")
    return problems


def _theme_problems(mapping: Mapping, facts: Facts, own: dict, key_problem: Callable) -> list[str]:
    """What is wrong with a mapping's theme block against the stored scan."""
    theme = mapping.theme
    problems = []
    if facts.themes is None:
        problems.append("the stored scan says nothing of themes")
    if theme.file not in own or own[theme.file].scope is not None:
        problems.append(f"file: {theme.file} isn't an unscoped file place with its own keys")
    else:
        for name, key in (("name", theme.name), *theme.choices.items()):
            if problem := key_problem(theme.file, key):
                problems.append(f"{name}: {problem}")
            elif (type := find_key(facts, theme.file, key).type) != "string":
                problems.append(f"{name}: {'/'.join(key)} is a {type} key, not a string one")
    for place in theme.folders:
        if place not in facts.places or facts.places[place].kind != "folder":
            problems.append(f"folders: {place} isn't a folder place")
    return problems


def _account_problems(mapping: Mapping, facts: Facts, own: dict, key_problem: Callable) -> list[str]:
    """What is wrong with a mapping's accounts against the stored scan. Each part's key is a secret one, since that is what keeps its value
    out of everything reap prints and records."""
    problems = []
    seen: set[KeyRef] = set()
    for name, parts in mapping.accounts.items():
        for part, ref in parts.items():
            here, place = f"{name}.{part}", own.get(ref.file)
            if place is None or place.scope is not None:
                problems.append(f"{here}: {ref.file} isn't an unscoped file place with its own keys")
            elif all(alternative.base == "private" for alternative in place.at):
                problems.append(f"{here}: {ref.file} is in the app's own storage, where reap can't write")
            elif problem := key_problem(ref.file, ref.key):
                problems.append(f"{here}: {problem}")
            elif not find_key(facts, ref.file, ref.key).secret:
                problems.append(f"{here}: {'/'.join(ref.key)} isn't marked secret in the stored scan")
            elif ref in seen:
                problems.append(f"{here}: another part has {'/'.join(ref.key)} already")
            seen.add(ref)
    return problems


def _kept_problems(mapping: Mapping, own: dict, facts: Facts) -> list[str]:
    """What is wrong with the files whose keys are left once changed on the device, against the stored scan."""
    problems = []
    for file in mapping.kept_on_device:
        if file not in own or own[file].scope is not None:
            problems.append(f"{file} isn't an unscoped file place with its own keys")
        elif is_private(facts, file):
            problems.append(f"{file} is in the app's own storage, where reap can't write")
    return problems


def raw_refusal(app: str, mapping: Mapping | None, facts: Facts, key: Key) -> str | None:
    """Why `apps.<app>.raw` can't set a key, with what to set instead; None when it can (docs/topics/settings.md#an-apps-
    own-keys). A folder only a pick grants; a key that moves a folder reap has a setting for, which also makes the folder
    and says what is left behind; the switch a look goes with; a theme's name and its choices, which are written once the theme
    is there; a button the by-hand layout names, since two lines would then ask for one button; and any key of a binds file only
    the app writes."""
    if key.type == "picker_uri":
        return "only a pick in the app grants what this key names, so writing it does nothing"
    for place in facts.places.values():
        if key.list_ is None and any(mover.by == "key" and (mover.file, mover.key) == (key.file, key.key) for mover in place.moved_by):
            if place.purpose in ("roms", "saves", "states"):
                return f"this key moves the app's {place.purpose} folder; set apps.{app}.settings.folders.{place.purpose}"
    if mapping is not None and mapping.shader is not None and mapping.shader.switch == KeyRef(key.file, key.key):
        return f"reap turns shaders on and off with a look; set apps.{app}.settings.{mapping.shader.setting}"
    if mapping is not None and mapping.theme is not None and key.file == mapping.theme.file:
        line = next((name for name, path in (("name", mapping.theme.name), *mapping.theme.choices.items()) if path == key.key), None)
        if line is not None:
            return f"reap writes this key once the theme is on the device and has the choice; set apps.{app}.theme.{line}"
    layout = f"apps.{app}.settings.controls.layout"
    if mapping is not None and mapping.lays_out(key.file, key.key):
        return f"reap lists this button with the layout; set {layout}"
    if facts.places[key.file].format in _PRIVATE_BINDS:
        return f"reap can't write this file, and the app's screens show no such value; set {layout} or apps.{app}.settings.hotkeys"
    return None


def check_mapping(mapping: Mapping, stored: StoredScan | None, settings: dict[str, Setting]) -> None:
    """Check what the mapping names against the app's stored scan and the settings list: every setting, file and
    key it names exists, and its values fit the setting. Every problem is listed in one ConfigError."""
    problems: list[str] = []
    names_more = bool(mapping.settings or mapping.binds is not None or mapping.pad is not None or mapping.unbound is not None)
    if mapping.by_hand is not None and names_more:
        problems.append("by_hand: every setting is set in the app, so the mapping takes no settings, binds, pad or unbound")
    if mapping.by_hand is not None and mapping.emulator is not None:
        problems.append("emulator: a by_hand mapping takes no emulator block")
    if mapping.by_hand is not None:
        for name, files in mapping.system_files.items():
            feeds = files.systems.values()
            unusable = any(feed.into or feed.beside_rom or feed.only_beside_rom or not feed.needs for feed in feeds)
            if files.cores or files.ask or files.also or unusable:
                problems.append(f"system_files.{name}: by_hand says where, so it takes systems, each with needs")
    if mapping.by_hand is not None and mapping.shader is not None:
        problems.append("shader: a by_hand mapping takes no shader block")
    if mapping.by_hand is not None and mapping.theme is not None:
        problems.append("theme: a by_hand mapping takes no theme block")
    if mapping.by_hand is not None and mapping.accounts:
        problems.append("accounts: a by_hand mapping takes no accounts block")
    if mapping.by_hand is not None and mapping.kept_on_device:
        problems.append("kept_on_device: a by_hand mapping takes no files")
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
            layout = mapping.settings.get("controls.layout")
            if binds.route == "by_hand" and layout is not None and layout.route == "by_hand":
                problems.append("binds: settings.controls.layout is by hand too, and an app's layout is one line")
            if binds.file not in own:
                problems.append(f"binds: {binds.file} isn't a file place with its own keys")
            elif problem := scoped_problem(binds.file):
                problems.append(f"binds: {problem}")
            else:
                at = own[binds.file].at
                private = bool(at) and all(alternative.base == "private" for alternative in at)
                if binds.route == "by_hand" and not private:
                    problems.append(f"binds: {binds.file} isn't in the app's own storage alone, so reap writes it: leave route and where out")
                elif binds.route == "file" and private:
                    problems.append(f"binds: {binds.file} is in the app's own storage, where reap can't write, so they need route: by_hand")
                keys = [(f"binds.{slot}", key) for slot, paths in binds.slots.items() for key in paths]
                for here, key in keys:
                    if problem := key_problem(binds.file, key):
                        problems.append(f"{here}: {problem}")
                    elif binds.route == "by_hand" and find_key(facts, binds.file, key).label is None:
                        problems.append(f"{here}: {'/'.join(key)} has no label in the stored scan to send you to")
        if mapping.pad is not None:  # a file with a button route is checked as that route's, a file adb can't write too
            buttons = {route.file for name, route in mapping.settings.items()
                       if route.route == "file" and name in settings and settings[name].type == "button"}
            if mapping.binds is not None and mapping.binds.route == "file":
                buttons.add(mapping.binds.file)
            for file, key in mapping.pad.keys.items():
                if file not in own:
                    problems.append(f"pad.{file}: not a file place with its own keys")
                elif problem := scoped_problem(file) or key_problem(file, key):
                    problems.append(f"pad.{file}: {problem}")
                elif file not in buttons:
                    problems.append(f"pad.{file}: reap writes no button in it, so it needs no pad's name")
        if mapping.refusals and not data_folder_moves(facts):
            problems.append("data_folder: this app's data folder can't move")
        for name, files in mapping.system_files.items():
            place = facts.places.get(name)
            if place is None or place.purpose != "bios":
                named = [other for other, each in facts.places.items() if each.purpose == "bios"]
                problems.append(f"system_files.{name}: not a bios place{_hint(name, named)}")
            elif not you_pick(place):
                if files.also is not None:
                    problems.append(f"system_files.{name}: also is added to a pick, and this isn't a folder you pick")
            elif files.ask is None and any(
                feed.needs or feed.into or feed.beside_rom or feed.only_beside_rom
                for systems in (files.systems, *files.cores.values()) for feed in systems.values()
            ):
                problems.append(f"system_files.{name}: a folder you pick is asked for by its place's holds, so without ask it takes no"
                                " needs, into, beside_rom or only_beside_rom")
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
        if mapping.shader is not None:
            problems.extend(f"shader: {problem}" for problem in _shader_problems(mapping, facts, own, settings, key_problem))
        if mapping.theme is not None:
            problems.extend(f"theme: {problem}" for problem in _theme_problems(mapping, facts, own, key_problem))
        problems.extend(f"accounts.{problem}" for problem in _account_problems(mapping, facts, own, key_problem))
        problems.extend(f"kept_on_device: {problem}" for problem in _kept_problems(mapping, own, facts))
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
            if setting.input is not None:
                problems.append(f"{here}: a number the {setting.input} rule reads takes no route")
                continue
            key = None
            if route.key is not None:
                if route.file not in own:
                    problems.append(f"{here}: {route.file} isn't a file place with its own keys")
                elif problem := scoped_problem(route.file):
                    problems.append(f"{here}: {problem}")
                elif problem := key_problem(route.file, route.key):
                    problems.append(f"{here}: {problem}")
                else:
                    key = find_key(facts, route.file, route.key)
                    if route.route == "by_hand" and key.label is None:
                        problems.append(f"{here}: {'/'.join(key.key)} has no label in the stored scan to send you to")
                    if route.route == "by_hand" and (route.where is None) != (key.menu_path is not None):
                        problems.append(
                            f"{here}: the stored scan says where {'/'.join(key.key)} is, so leave where out" if key.menu_path is not None
                            else f"{here}: the stored scan doesn't say where {'/'.join(key.key)} is, so where has to"
                        )
            problems.extend(f"{here}: {problem}" for problem in _value_problems(setting, route, key))
    if problems:
        raise ConfigError(f"{mapping.app}.yaml:\n  " + "\n  ".join(problems))
