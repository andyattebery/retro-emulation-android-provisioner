"""What every module of reap.appdata uses: the buttons and slots, the checks of one value, what a model's facts were
read from, a scalar as text, the JSON forms, the atomic write, and where the shipped data is."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Callable
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

# The settings and the mappings (docs/topics/settings.md). A button is a position on the handheld; a slot is
# what a mapping binds: a button, or a stick direction.
BUTTONS = ("north", "south", "east", "west", "l1", "r1", "l2", "r2", "l3", "r3", "up", "down", "left", "right", "select", "start")
SLOTS = BUTTONS + ("left_stick_up", "left_stick_down", "left_stick_left", "left_stick_right", "right_stick_up", "right_stick_down", "right_stick_left", "right_stick_right")

CARD = "card:"  # what starts a folder on the device's SD card


def _check(name: str, value: Any, allowed: tuple[str, ...]) -> None:
    if value not in allowed:
        raise ValueError(f"{name} must be one of {', '.join(allowed)}, not {value!r}")


def _path(key: Any) -> tuple[str, ...]:
    if isinstance(key, str):
        return (key,)
    if isinstance(key, (list, tuple)) and key and all(isinstance(part, str) for part in key):
        return tuple(key)
    raise ValueError(f"a key is a list of names, not {key!r}")


def _text_field(name: str, value: Any) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} is non-empty text, not {value!r}")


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


_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


@dataclass(frozen=True)
class Probed:
    """What a model's facts were read from, which a firmware update changes: the model string, ro.build.fingerprint, the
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


def text(value: Any) -> str:
    """A YAML scalar as reap writes it: a bool as true or false, anything else as str gives it."""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def no_folder(value: Any) -> bool:
    """Whether a folder's value is `none`, in any case: people write YAML's nothing as `None` too, and Android's shared storage
    takes `None` and `none` for one folder."""
    return isinstance(value, str) and value.casefold() == "none"


def on_the_card(value: Any) -> str | None:
    """The folder on the device's SD card that a value written with `card:` names (docs/topics/settings.md#a-folder-on-the-sd-card),
    without slashes around it: `ROMs` for `card:ROMs`, in any case, and nothing for the card itself. None for any other value."""
    if not isinstance(value, str) or value[: len(CARD)].casefold() != CARD:
        return None
    return value[len(CARD) :].strip(" /")


# Added to a refusal of a value YAML retyped (config/user.py keeps YAML 1.1's bools and ints), which would
# otherwise contradict what the user typed: `frameskip_mode: off` arrives as False.
_QUOTE_IT = "; YAML reads an unquoted off/on/yes/no as true/false (and 0x1F, 808080 or 4:3 as a number), so quote it"


def _drop_none(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    return {name: value for name, value in pairs if value is not None}


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def _lines(items: list[str], indent: str = "    ") -> list[str]:
    return [f"{indent}{item}{',' if i < len(items) - 1 else ''}" for i, item in enumerate(items)]


def _write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def data_dir() -> Path:
    """reap/data in the installed package: src/reap/data in a development checkout."""
    return Path(str(resources.files("reap") / "data"))
