"""Each core's stored facts, reap/data/cores/<core>.scan.json: its library_name, the frame it draws each system at, with the
options that size was read at, and its own options, written and refused the way the stored scan is."""

from __future__ import annotations

import difflib
import json
import re
from dataclasses import dataclass, field
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any

import yaml

from reap.appdata.common import _QUOTE_IT, _built, _json, _lines, _record, _text_field, _write_atomic, text
from reap.appdata.native import Native, native_from, native_json
from reap.errors import ConfigError

# A core's stored facts, in data/cores/<core>.scan.json, read from its source by reap-scan cores.
CORE_FORMAT = 1

# The words a core's choices use for yes and no, in any case: what YAML's true and false are matched to.
_YES = ("enabled", "on", "true", "yes")
_NO = ("disabled", "off", "false", "no")
_NUMBER = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)", re.ASCII)
_UNWRITABLE = re.compile(r'["\r\n]')  # what a value in one of RetroArch's options files can't hold, as in retroarch.cfg
_LISTED = 800  # the most characters of choices an error lists; a longer list is for `reap config options` to give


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


def _bare(choice: str) -> Any:
    """What YAML reads a choice as when it has no quotes; the choice itself where it can't, as for *x or 2001-99-99."""
    try:
        return yaml.safe_load(choice)
    except (yaml.YAMLError, ValueError):
        return choice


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

    def choice(self, value: Any) -> str | None:
        """The choice a config's value means, in the core's own word, or None where it means none
        (docs/topics/settings.md#a-cores-options): text as it is, a number the one choice that reads as that number, and
        true or false the one choice that is a word for yes or for no. An open option takes any text its file can hold."""
        names = [name for name, _label in self.values]
        if isinstance(value, str):
            return value if value in names or (self.open and not _UNWRITABLE.search(value)) else None
        if isinstance(value, bool):
            found = [name for name in names if name.lower() in (_YES if value else _NO)]
        elif isinstance(value, (int, float)):
            found = [name for name in names if _NUMBER.fullmatch(name) and float(name) == value]
        else:
            return None
        return found[0] if len(found) == 1 else None

    def check(self, value: Any, core: str) -> str | None:
        """What is wrong with a config's value for this option of `core`'s, or None when it means one of the choices."""
        if self.choice(value) is not None:
            return None
        if self.open:
            if isinstance(value, str):
                return "a value in RetroArch's options file can't hold a line break or a double quote"
            return f"the core makes its choices when it runs, so reap takes any text, not {value!r}{_QUOTE_IT}"
        listed = ", ".join(self.typed(name) for name, _label in self.values)
        if len(listed) > _LISTED:
            listed = f"its {len(self.values)} choices, which `reap config options {core}` lists"
        if isinstance(value, bool):  # quoting it wouldn't help: 'on' is no choice either
            typed, means, words = ("on or yes", "yes", _YES) if value else ("off or no", "no", _NO)
            read = f"expected one of {listed}; YAML reads an unquoted {typed} as {text(value)}"
            shown = [name for name, label in self.values if (label or "").lower() in words]  # the menu's word, as Off for 0
            return f"{read}{self._hint(shown)}" if len(shown) == 1 else f"{read}, and no one choice here means {means}"
        if hint := self._hint(self._meant(value) if isinstance(value, str) else self._meant_number(value)):
            return f"expected one of {listed}, not {value!r}{hint}"
        quote = "" if isinstance(value, str) else "; YAML reads an unquoted 4:3 or 0x1F as a number, so quote a text like those"
        return f"expected one of {listed}, not {value!r}{quote}"

    def _hint(self, meant: list[str]) -> str:
        """The question that offers the choices a value was likely meant for; empty for none, and for too many to be a hint."""
        return f" (did you mean {' or '.join(f'`{self.typed(name)}`' for name in meant)}?)" if 0 < len(meant) <= 3 else ""

    def _meant(self, value: str) -> list[str]:
        """The choice a text that is none was likely meant for: one in another case, one by the menu's word for it, or the
        closest spelling."""
        for name, label in self.values:
            if value.casefold() in (name.casefold(), (label or name).casefold()):
                return [name]
        return difflib.get_close_matches(value, [name for name, _label in self.values], n=1, cutoff=0.6)

    def _meant_number(self, value: int | float) -> list[str]:
        """The choices a number that is none was likely meant for: one YAML reads as that number when it has no quotes, such as
        4:3, or else each that is the number with a unit, such as 150%."""
        number = text(int(value) if isinstance(value, float) and value.is_integer() else value)
        with_unit = re.compile(rf"\+?{re.escape(number)}[ _]?[A-Za-z%].*")
        names = [name for name, _label in self.values]
        misread = [name for name in names if isinstance(bare := _bare(name), (int, float)) and not isinstance(bare, bool) and bare == value]
        return misread or [name for name in names if with_unit.fullmatch(name) and not name.startswith("0x")]

    def typed(self, choice: str) -> str:
        """A choice as you'd type it in config.yaml: quoted where YAML would read the bare word as something this option
        doesn't match to it, such as '4:3', or would drop part of it, such as a space at its end; and quoted where it holds a
        bracket, so that nobody takes 'mame (ym2612)' for a choice `mame` and a remark."""
        style = "'" if "(" in choice else None
        dumped = yaml.safe_dump([choice], default_style=style, default_flow_style=True, allow_unicode=True, width=float("inf")).strip()[1:-1]
        return choice if isinstance(bare := _bare(choice), (bool, int, float)) and self.choice(bare) == choice else dumped


def option_json(option: CoreOption) -> dict[str, Any]:
    data: dict[str, Any] = {"label": option.label, "default": option.default, "values": [list(choice) for choice in option.values]}
    return {**data, "open": True} if option.open else data


def _option_from(data: Any, path: str) -> CoreOption:
    _record(data, path, ("label", "default", "values"), ("open",))
    if not isinstance(data["values"], list) or not all(isinstance(choice, list) for choice in data["values"]):
        raise ValueError(f"{path}: values: expected a list of pairs, not {data['values']!r}")
    return _built(path, CoreOption, data["label"], data["default"], tuple(tuple(choice) for choice in data["values"]), data.get("open", False))


@dataclass(frozen=True)
class CoreFrame:
    """The frame a core draws one system at: its size and aspect, None for a system with no one size, and `at`, each option it goes
    by with the value it was read at, which is the option's default. With another value the core draws a size reap doesn't know."""

    native: Native | None = None
    at: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.native is not None and not isinstance(self.native, Native):
            raise ValueError(f"a frame is a size and an aspect, or null, not {self.native!r}")
        if not isinstance(self.at, dict) or not all(isinstance(text, str) and text for each in self.at.items() for text in each):
            raise ValueError(f"at is a map of options, each with its value, not {self.at!r}")


def frame_json(frame: CoreFrame) -> dict[str, Any] | None:
    """A frame that goes by no option is its size alone, null for none."""
    if not frame.at:
        return native_json(frame.native)
    return {**(native_json(frame.native) or {"size": None, "aspect": None}), "at": dict(sorted(frame.at.items()))}


def _frame_from(data: Any, path: str) -> CoreFrame:
    if not isinstance(data, dict) or "at" not in data:
        return CoreFrame(native_from(data, path))
    _record(data, path, ("size", "aspect", "at"))
    size = None if data["size"] is None and data["aspect"] is None else {"size": data["size"], "aspect": data["aspect"]}
    return _built(path, CoreFrame, native_from(size, path), data["at"])


@dataclass(frozen=True)
class StoredCore:
    """A core's stored facts: its library_name, which RetroArch names the core's config, remap and options folders
    after, read from retro_get_system_info, and `native`, the frame it draws each of reap's systems at; a system with no entry
    wasn't read. `options` holds the core's own options by key, None for a core
    whose options aren't read. `made_keys` holds the keys the core makes as it runs, which `options` can't: a pattern for each
    family, where * stands for any text, with what the core makes one for. `reap-scan cores accept` writes it, and Apps.core
    gives it to the settings step."""

    core: str
    source: CoreSource
    library_name: str
    native: dict[str, CoreFrame] = field(default_factory=dict)
    options: dict[str, CoreOption] | None = None
    made_keys: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _text_field("core", self.core)
        _text_field("library_name", self.library_name)
        for system, frame in self.native.items():
            if not isinstance(system, str) or not system:
                raise ValueError(f"native: a system id is non-empty text, not {system!r}")
            if not isinstance(frame, CoreFrame):
                raise ValueError(f"native.{system} is a frame, not {frame!r}")
        if not isinstance(self.made_keys, dict):
            raise ValueError(f"made_keys is a map of patterns, not {self.made_keys!r}")
        for pattern, one_for in self.made_keys.items():
            if not isinstance(pattern, str) or not re.fullmatch(r"[^*?\[\]]+(?:\*[^*?\[\]]*)+", pattern):
                raise ValueError(f"made_keys: a pattern is the start of a key and a *, not {pattern!r}")
            _text_field(f"made_keys.{pattern}", one_for)
        if self.options is None:
            if self.made_keys:
                raise ValueError("made_keys is for a core whose options are read")
            if any(frame.at for frame in self.native.values()):
                raise ValueError("a frame's at is for a core whose options are read")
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
        for system, frame in self.native.items():
            for key, value in frame.at.items():
                if key not in self.options or self.options[key].default != value:
                    raise ValueError(f"native.{system}.at: {value!r} isn't the default of an option {key}")

    def made_key(self, key: str) -> str | None:
        """What the core makes this key one for, where it's a key it makes as it runs; else None."""
        return next((one_for for pattern, one_for in self.made_keys.items() if fnmatchcase(key, pattern)), None)


def dump_core(s: StoredCore) -> str:
    """The facts as data/cores/<core>.scan.json holds them: format, core, source, library_name, native (one system per line),
    options (one per line), and made_keys (one per line) where the core makes any."""
    source = {"repository": s.source.repository, "branch": s.source.branch, "commit": s.source.commit}
    systems = [f"{_json(system)}: {_json(frame_json(frame))}" for system, frame in sorted(s.native.items())]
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
        native = {system: _frame_from(value, f"native.{system}") for system, value in data["native"].items()}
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
