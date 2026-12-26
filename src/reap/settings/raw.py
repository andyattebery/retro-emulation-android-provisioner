"""An app's own keys from the config, `apps.<app>.raw` (docs/topics/writing.md#an-apps-own-keys), for the settings step:
each as a change to a file adb can write, or, for one in the app's own storage, as an instruction. `app_wanted` then puts
them over the settings that write the same keys. Nothing here names an app."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from reap.appdata import Facts, Key, StoredScan, find_key, raw_text, same_value, text
from reap.settings.wanted import Instruction, KeyChange, Note


def _keys(level: dict, facts: Facts, file: str, prefix: tuple[str, ...] = ()) -> Iterator[tuple[tuple[str, ...], Key, Any]]:
    """Each key under a raw file's map: its key path as the config names it, its stored key and its value."""
    for name, value in level.items():
        path = (*prefix, name)
        key = find_key(facts, file, path)
        if key is not None:
            yield path, key, value
        elif isinstance(value, dict):
            yield from _keys(value, facts, file, path)


def _is_private(facts: Facts, file: str) -> bool:
    """Whether a file is in the app's own storage wherever the app keeps it, so adb never reaches it."""
    return all(alternative.base == "private" for alternative in facts.places[file].at)


def _by_hand(app: str, file: str, path: tuple[str, ...], key: Key, value: Any, written: str) -> Instruction | Note | None:
    """A key adb can't write, as a step for you: the app's own name for it, on the screen it's on where the stored scan
    says which. One the app shows under no name reap knows is a note, unless the app starts with that value."""
    name = f"{file} {'/'.join(path)}"
    is_default = key.default is not None and same_value(key, written, key.default)
    if key.label is None:
        if is_default:
            return None
        return Note(f"{app}: reap can't write {name}, which is in the app's own storage, and doesn't know where the app shows it")
    shown = "(secret)" if key.secret else dict(key.values or ()).get(text(value)) or written
    if key.type == "bool":
        shown = "on" if value else "off"
    if not shown:
        shown = "(empty)"
    where = f"{' > '.join(key.menu_path)}: {key.label} = {shown}" if key.menu_path else f"{key.label} = {shown}, in {app}'s settings"
    return Instruction(
        f"raw[{file}/{'/'.join(path)}]", f"raw {name}: {where}", is_default=is_default, ref=(file, path), value=written,
    )


def raw_wanted(app: str, raw: dict[str, dict] | None, stored: StoredScan | None) -> list[KeyChange | Instruction | Note]:
    """`apps.<app>.raw`, checked as the config loaded: what each key asks for, in the config's order."""
    got: list[KeyChange | Instruction | Note] = []
    for file, level in (raw or {}).items():
        for path, key, value in _keys(level, stored.facts, file):
            written = raw_text(stored.facts, key, value)
            if _is_private(stored.facts, file):
                item = _by_hand(app, file, path, key, value, written)
                got += [item] if item is not None else []
            else:
                got.append(KeyChange(file, path, written, f"raw {file} {'/'.join(path)}", why=f"apps.{app}.raw"))
    return got
