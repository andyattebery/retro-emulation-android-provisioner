"""Each core's stored facts, reap/data/cores/<core>.scan.json: its library_name, the frame it draws each system at and its
own options, written and refused the way the stored scan is."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any

from reap.appdata.common import _built, _json, _lines, _record, _text_field, _write_atomic
from reap.appdata.native import Native, native_from, native_json
from reap.errors import ConfigError

# A core's stored facts, in data/cores/<core>.scan.json, read from its source by reap-scan cores.
CORE_FORMAT = 1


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
class CoreOption:
    """One of a core's own options, as its Android arm64 build declares it. `label` is its plain name in RetroArch's menu,
    not the shorter one shown under a category. `values` holds its choices in the core's order, each with the menu's word
    for it, or None. `default` is the choice RetroArch starts at. `open` says the core makes its choices when it runs, so
    `values` isn't the whole of them, and may hold none, and `default` is None where that is made then too."""

    label: str
    default: str | None
    values: tuple[tuple[str, str | None], ...]
    open: bool = False

    def __post_init__(self) -> None:
        _text_field("label", self.label)
        if not isinstance(self.open, bool):
            raise ValueError(f"open is true or left out, not {self.open!r}")
        if self.default is not None or not self.open:
            _text_field("default", self.default)
        for choice in self.values:
            if not (isinstance(choice, tuple) and len(choice) == 2 and isinstance(choice[0], str) and (choice[1] is None or isinstance(choice[1], str))):
                raise ValueError(f"a choice is its value and its label, or null, not {choice!r}")
        names = [value for value, _label in self.values]
        if len(set(names)) != len(names):
            raise ValueError("a choice is listed twice")
        if not self.open and (len(names) < 2 or self.default not in names):
            raise ValueError("an option that isn't open has two choices or more, its default among them")


def option_json(option: CoreOption) -> dict[str, Any]:
    data: dict[str, Any] = {"label": option.label, "default": option.default, "values": [list(choice) for choice in option.values]}
    return {**data, "open": True} if option.open else data


def _option_from(data: Any, path: str) -> CoreOption:
    _record(data, path, ("label", "default", "values"), ("open",))
    if not isinstance(data["values"], list) or not all(isinstance(choice, list) for choice in data["values"]):
        raise ValueError(f"{path}: values: expected a list of pairs, not {data['values']!r}")
    return _built(path, CoreOption, data["label"], data["default"], tuple(tuple(choice) for choice in data["values"]), data.get("open", False))


@dataclass(frozen=True)
class StoredCore:
    """A core's stored facts: its library_name, which RetroArch names the core's config, remap and options folders
    after, read from retro_get_system_info, and `native`, the frame it draws each of reap's systems at, None for a system
    with no one size; a system with no entry wasn't read. `options` holds the core's own options by key, None for a core
    whose options aren't read. `made_keys` holds the keys the core makes as it runs, which `options` can't: a pattern for each
    family, where * stands for any text, with what the core makes one for. `reap-scan cores accept` writes it, and Apps.core
    gives it to the settings step."""

    core: str
    source: CoreSource
    library_name: str
    native: dict[str, Native | None] = field(default_factory=dict)
    options: dict[str, CoreOption] | None = None
    made_keys: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _text_field("core", self.core)
        _text_field("library_name", self.library_name)
        for system, native in self.native.items():
            if not isinstance(system, str) or not system:
                raise ValueError(f"native: a system id is non-empty text, not {system!r}")
            if native is not None and not isinstance(native, Native):
                raise ValueError(f"native.{system} is a size and an aspect, or null, not {native!r}")
        if not isinstance(self.made_keys, dict):
            raise ValueError(f"made_keys is a map of patterns, not {self.made_keys!r}")
        for pattern, one_for in self.made_keys.items():
            if not isinstance(pattern, str) or not re.fullmatch(r"[^*?\[\]]+(?:\*[^*?\[\]]*)+", pattern):
                raise ValueError(f"made_keys: a pattern is the start of a key and a *, not {pattern!r}")
            _text_field(f"made_keys.{pattern}", one_for)
        if self.options is None:
            if self.made_keys:
                raise ValueError("made_keys is for a core whose options are read")
            return
        if not isinstance(self.options, dict) or not self.options:
            raise ValueError(f"options is a map of the core's options, or null when they aren't read, not {self.options!r}")
        for key, option in self.options.items():
            if not isinstance(key, str) or not key:
                raise ValueError(f"options: a key is non-empty text, not {key!r}")
            if not isinstance(option, CoreOption):
                raise ValueError(f"options.{key} is an option, not {option!r}")
            if self.made_key(key):
                raise ValueError(f"options.{key} is one of made_keys too")

    def made_key(self, key: str) -> str | None:
        """What the core makes this key one for, where it's a key it makes as it runs; else None."""
        return next((one_for for pattern, one_for in self.made_keys.items() if fnmatchcase(key, pattern)), None)


def dump_core(s: StoredCore) -> str:
    """The facts as data/cores/<core>.scan.json holds them: format, core, source, library_name, native (one system per line),
    options (one per line), and made_keys (one per line) where the core makes any."""
    source = {"repository": s.source.repository, "branch": s.source.branch, "commit": s.source.commit}
    systems = [f"{_json(system)}: {_json(native_json(native))}" for system, native in sorted(s.native.items())]
    native = ['  "native": {', *_lines(systems), "  },"] if systems else ['  "native": {},']
    listed = [f"{_json(key)}: {_json(option_json(option))}" for key, option in sorted(s.options.items())] if s.options else []
    made = [f"{_json(pattern)}: {_json(one_for)}" for pattern, one_for in sorted(s.made_keys.items())]
    options = ['  "options": {', *_lines(listed), "  }"] if listed else ['  "options": null']
    if made:
        options = [*options[:-1], f"{options[-1]},", '  "made_keys": {', *_lines(made), "  }"]
    lines = [
        "{",
        f'  "format": {CORE_FORMAT},',
        f'  "core": {_json(s.core)},',
        f'  "source": {_json(source)},',
        f'  "library_name": {_json(s.library_name)},',
        *native,
        *options,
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
        _record(data, "", ("format", "core", "source", "library_name", "native", "options"), ("made_keys",))
        source = CoreSource(**_record(data["source"], "source", ("repository", "branch", "commit")))
        if not isinstance(data["native"], dict):
            raise ValueError(f"native: expected a map, not {data['native']!r}")
        native = {system: native_from(value, f"native.{system}") for system, value in data["native"].items()}
        options = data["options"]
        if isinstance(options, dict):
            options = {key: _option_from(value, f"options.{key}") for key, value in options.items()}
        stored = StoredCore(data["core"], source, data["library_name"], native, options, data.get("made_keys", {}))
    except ValueError as exc:
        raise ConfigError(f"{path}: {exc}") from exc
    if stored.core != core:
        raise ConfigError(f"{path}: it holds {stored.core}'s facts, not {core}'s")
    if dump_core(stored) != text:
        raise ConfigError(f"{path}: not exactly what accept writes, so it was edited by hand; accept the core again")
    return stored
