"""reap's settings list, reap/data/settings.json (docs/topics/settings.md#how-a-setting-is-defined)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from reap.appdata.common import BUTTONS, _QUOTE_IT, _check, data_dir, no_folder, text
from reap.errors import ConfigError

SETTING_TYPES = ("button", "enum", "path", "folder", "absolute_path")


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
        if self.type == "path" and no_folder(value):  # only a `folder` can stay where the app keeps it
            return "expected a path on the device, not none"
        if isinstance(value, str) and value:
            return None
        return f"expected a path on the device, as text{', or none' if self.type == 'folder' else ''}"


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
