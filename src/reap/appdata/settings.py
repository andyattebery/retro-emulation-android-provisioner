"""reap's settings list, reap/data/settings.json (docs/topics/settings.md#how-a-setting-is-defined)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from reap.appdata.common import BUTTONS, _QUOTE_IT, _check, data_dir, no_folder, on_the_card, text
from reap.errors import ConfigError

SETTING_TYPES = ("button", "enum", "path", "folder", "absolute_path", "bool", "number", "shader")
NO_SHADER = "none"  # a shader setting's value for no shader at that level
_SHADER_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")

CARD_REFUSED = ("`card:` is for folders.roms and folders.system_files: apps write to this one, and Android may not let them write to a card."
                " The card's whole path works here, /storage/ and its id")


def shader_name(value: Any) -> bool:
    """Whether a value has a shader name's form, lower-case words joined by `-`: a name in the table of shader names, or
    `none` (docs/topics/settings.md#shaders). Whether the table has the name is the merged config's to check."""
    return isinstance(value, str) and _SHADER_NAME.fullmatch(value) is not None
RULES = ("integer_fit", "resolution_fit")  # what works a derived value out; each has its handler in reap.settings.rules
_FIELDS = ("values", "min", "max", "whole", "derived", "input", "card")  # what an entry may hold beside its type


@dataclass(frozen=True)
class Setting:
    """One of reap's settings: its name, group.name; its value type; for an enum, its values as text; and for a number, the
    `min` and `max` it is between, and whether it's `whole`. `derived` names the rule that works a value out for one app or
    one system on one device, by the value as text: a bool's own `true` or `false`, or a word a number takes beside its
    numbers. `input` names the rule that reads the setting: such a number reaches no app. `card` is for a folder that `card:` may put
    on the device's SD card."""

    name: str
    type: str
    values: tuple[str, ...] | None = None
    min: int | float | None = None
    max: int | float | None = None
    whole: bool = False
    derived: tuple[tuple[str, str], ...] = ()
    input: str | None = None
    card: bool = False

    def __post_init__(self) -> None:
        _check("type", self.type, SETTING_TYPES)
        if (self.type == "enum") != (self.values is not None):
            raise ValueError("an enum needs values, and only an enum does")
        bounds = (self.min, self.max)
        if self.type == "number":
            if not all(_is_number(bound) for bound in bounds) or self.min >= self.max:
                raise ValueError(f"a number needs min and max, two numbers, the smaller first, not {self.min!r} and {self.max!r}")
            if self.whole and not all(isinstance(bound, int) for bound in bounds):
                raise ValueError("a whole number's min and max are whole numbers")
        elif bounds != (None, None) or self.whole:
            raise ValueError("only a number has min, max or whole")
        if not isinstance(self.whole, bool):
            raise ValueError(f"whole is true or false, not {self.whole!r}")
        if self.card and (self.card is not True or self.type not in ("path", "folder")):
            raise ValueError("card is true, and only for a path or a folder")
        self._check_rules()
        parts = self.name.split(".") if isinstance(self.name, str) else []
        if len(parts) != 2 or not all(parts):
            raise ValueError(f"a setting's name is group.name, not {self.name!r}")
        if self.values is not None:
            if not isinstance(self.values, (list, tuple)) or not self.values or not all(isinstance(v, (str, int, float)) for v in self.values):
                raise ValueError(f"an enum's values are a list of one or more values, not {self.values!r}")
            object.__setattr__(self, "values", tuple(text(v) for v in self.values))

    def _check_rules(self) -> None:
        derived = tuple(self.derived.items()) if isinstance(self.derived, dict) else tuple(self.derived)
        for word, rule in derived:
            _check(f"derived.{word}: a rule", rule, RULES)
            if self.type == "bool":
                _check("a bool's derived value", word, ("true", "false"))
            elif self.type != "number":
                raise ValueError("only a bool or a number has a derived value")
            elif not word.isidentifier():
                raise ValueError(f"a number's derived value is a word, not {word!r}")
        object.__setattr__(self, "derived", derived)
        if self.input is not None:
            _check("input", self.input, RULES)
            if self.type != "number" or derived:
                raise ValueError("a rule's input is a number with no derived value")

    def rule_for(self, value: Any) -> str | None:
        """The rule that works `value` out, or None when it's a plain value."""
        return dict(self.derived).get(text(value))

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
        if self.type == "bool":
            return None if isinstance(value, bool) else f"expected true or false, not {value!r}"
        if self.type == "shader":
            return None if shader_name(value) else f"expected a shader name (lower-case words joined by -) or {NO_SHADER}, not {value!r}"
        if self.type == "number":
            words = [word for word, _rule in self.derived]
            if value in words or (_is_number(value, self.whole) and self.min <= value <= self.max):
                return None
            kind = "a whole number" if self.whole else "a number"
            return f"expected {kind} from {self.min} to {self.max}{''.join(f', or {word}' for word in words)}, not {value!r}"
        if self.type in ("path", "folder", "absolute_path") and (folder := on_the_card(value)) is not None:
            return self._check_card(folder)
        if self.type == "absolute_path":
            if isinstance(value, str) and value.startswith("/"):
                return None
            return "expected an absolute path, starting with /"
        if self.type == "path" and no_folder(value):  # only a `folder` can stay where the app keeps it
            return "expected a path on the device, not none"
        if isinstance(value, str) and value:
            return None
        return f"expected a path on the device, as text{', or none' if self.type == 'folder' else ''}"

    def _check_card(self, folder: str) -> str | None:
        """What is wrong with `card:` and a folder as this setting's value, or None when it fits."""
        if self.type == "absolute_path":
            return ("`card:` would take every folder to the card, your saves with them; write it in folders.roms and folders.system_files,"
                    " or give the card's whole path here")
        if not self.card:
            return CARD_REFUSED
        fits = folder and not {".", ".."} & set(folder.split("/"))
        return None if fits else "expected a folder on the SD card after `card:`, such as card:ROMs"


def _is_number(value: Any, whole: bool = False) -> bool:
    """Whether a value is a number, and with `whole` one written with no decimal point. A bool isn't one."""
    kinds = int if whole else (int, float)
    return isinstance(value, kinds) and not isinstance(value, bool)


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
    `name: {type, …}`, with the fields its type takes, is a ConfigError naming the file."""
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
                raise ValueError("a setting is a map of its type and what its type takes")
            extra = sorted(set(entry) - {"type", *_FIELDS})
            if extra:
                raise ValueError(f"a setting holds only type, {', '.join(_FIELDS)}, not {', '.join(extra)}")
            if not isinstance(entry.get("derived", {}), dict):
                raise ValueError("derived maps a value to the rule that works it out")
            settings[name] = Setting(name, **entry)
        except ValueError as exc:
            raise ConfigError(f"{path}: {name}: {exc}") from exc
    return settings
