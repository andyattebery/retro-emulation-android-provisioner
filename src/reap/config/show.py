"""Text for `reap config show`: every value and the tier that set it (docs/topics/configuration.md)."""

from __future__ import annotations

from collections.abc import Collection, Mapping
from types import MappingProxyType
from typing import Any, Iterator

from reap.config.options import running_core
from reap.config.resolve import Resolved

# Columns align up to these widths. A longer key or value runs over on its own row, so one outlier
# (Obtainium's source settings, mupen64plus_next's builds) doesn't push every row past the terminal.
KEY_WIDTH_MAX = 48
VALUE_WIDTH_MAX = 24


def _leaves(values: dict, prefix: tuple[str, ...] = ()) -> Iterator[tuple[tuple[str, ...], Any]]:
    for key in sorted(values):
        value = values[key]
        path = prefix + (key,)
        if isinstance(value, dict) and value and path not in MODEL_ROWS:
            yield from _leaves(value, path)
        else:
            yield path, value


def _text(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return "[" + ", ".join(_text(item) for item in value) + "]"
    if isinstance(value, dict):
        return "{" + ", ".join(f"{k}: {_text(v)}" for k, v in value.items()) + "}"
    return str(value)


def _controller(value: dict) -> str:
    return f"{value['probed']['model']}: {', '.join(value['arrangements'])}"


def _screen(value: dict) -> str:
    screens = ", ".join(f"{screen['name']} {'x'.join(map(str, screen['held']))}" for screen in value["screens"])
    return f"{value['probed']['model']}: {screens}"


# A model's facts are one row for each block: the model probed and its arrangements, or its screens as held. A higher
# tier replaces a block whole (reap.config.merge.ATOMIC), so one tier sets all of its leaves.
MODEL_ROWS = {("controller",): _controller, ("screen",): _screen}


def _unused(path: tuple[str, ...], resolved: Resolved) -> bool:
    """Whether a value has no effect: a core under another emulator than RetroArch, or a built-in setting for one app, core
    or system where you set that setting for every app, since any of yours beats a built-in one; so does an option of yours for a
    core beat a built-in one for a system on it."""
    if len(path) == 3 and path[0] == "systems" and path[2] == "core":
        return resolved.values["systems"][path[1]].get("emulator") != "retroarch"
    if len(path) == 5 and path[2] == "settings":
        return path not in resolved.yours and path[2:] in resolved.yours
    if len(path) == 4 and path[0] == "systems" and path[2] == "options":
        core = running_core(resolved.values["systems"][path[1]])
        return path not in resolved.yours and ("cores", core, "options", path[3]) in resolved.yours
    return False


def render(
    resolved: Resolved,
    secret: set[tuple[str, ...]] | frozenset[tuple[str, ...]] = frozenset(),
    answers: Mapping[tuple[str, ...], str] = MappingProxyType({}),
    unused: Collection[tuple[str, ...]] = (),
) -> str:
    """One row per leaf, and one for each block of a model's facts: its path, its value, and the tier that set it. A path in
    `secret` (a raw key the stored scan marks secret: reap.config.settings.secret_paths) shows (secret) in place of
    its value. `answers` is what a value reap works out comes to (reap.settings.rules.answers), shown after it. `unused` is the
    systems' options that do nothing (reap.config.options.unused_options)."""
    rows = []
    for path, value in _leaves(resolved.values):
        if path in secret:
            text = "(secret)"
        elif path in MODEL_ROWS:
            text = MODEL_ROWS[path](value)
        else:
            text = _text(value) + (" (unused)" if path in unused or _unused(path, resolved) else "")
            text += f" ({answers[path]})" if path in answers else ""
            text += f" ({resolved.on_card[path]})" if path in resolved.on_card else ""
        rows.append((".".join(path), text, resolved.sources.get(path, "")))
    key_width = max((len(r[0]) for r in rows if len(r[0]) <= KEY_WIDTH_MAX), default=0)
    value_width = max((len(r[1]) for r in rows if len(r[1]) <= VALUE_WIDTH_MAX), default=0)
    return "\n".join(f"{k:<{key_width}}  {v:<{value_width}}  {s}".rstrip() for k, v, s in rows)
