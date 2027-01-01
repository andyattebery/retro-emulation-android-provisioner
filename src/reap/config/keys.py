"""The text of `reap config keys` (docs/topics/settings.md#finding-a-key): an app's own keys, as `apps.<app>.raw` takes them, each with
where the app shows it and what it takes, as far as the app's stored scan has them."""

from __future__ import annotations

import difflib

import yaml

from reap.appdata import Apps, Facts, Key, Mapping, bool_words, check_raw_value, is_private, raw_files, raw_refusal, spelled

_SECRET = "a secret, by name: secret:<name>, env:<NAME>, command:<command line> or none"
_REFUSED = "not under raw"
_TAKES = {  # what a key with no choices takes, by its type
    "int": "a whole number",
    "float": "a number",
    "hex": "hexadecimal digits",
    "string": "text",
    "path": "a path on the device",
    "string_set": "a list of text",
    "keyboard_key": "a keyboard key, in the app's own form",
    "button": "a button, in the app's own form",
    "axis": "an axis and its way, in the app's own form",
    "mouse_button": "a mouse button, in the app's own form",
    "binding": "the app's own list of inputs",
    "enum": "one of a list kept elsewhere",  # values_from: no file a raw key can name has one
}


def no_keys(app: str, apps: Apps) -> str | None:
    """Why reap can't list an app's keys, or None when it can."""
    scanned = apps.scanned()
    if app in scanned:  # by the list, not by whether the file opens: where the file system ignores case, ESDE's would
        return None
    close = difflib.get_close_matches(app.lower(), scanned, n=1, cutoff=0.6)
    hint = f"; did you mean `{close[0]}`?" if close else f" (the apps it has one of: {', '.join(scanned)})"
    return f"reap has no stored scan of an app `{app}`, so it knows none of its keys{hint}"


def _typed(key: Key, choice: str) -> str:
    """A choice as you'd type it in config.yaml: quoted where YAML would read the bare word as something reap refuses for the key,
    such as 'no', and where it holds a comma or a bracket, so that the list stays clear."""
    quoted = yaml.safe_dump([choice], default_flow_style=True, allow_unicode=True, width=float("inf"), default_style="'" if "(" in choice else None).strip()[1:-1]
    if quoted == choice or not choice.isdecimal():
        return quoted
    return choice if check_raw_value(key, yaml.safe_load(choice)) is None else quoted


def _choices(key: Key) -> str:
    listed, marked = [], False
    for value, label in key.values:
        typed = _typed(key, value)
        said = [label] if label and label.casefold() not in (value.casefold(), typed.casefold()) else []
        if key.default is not None and not marked and key.default in (value, spelled(key, value)):
            said, marked = [*said, "default"], True
        listed.append(f"{typed} ({', '.join(said)})" if said else typed)
    return ", ".join(listed) + (f"; starts as {key.default!r}" if key.default is not None and not marked else "")


def _sets_nothing(mapping: Mapping | None) -> bool:
    """Whether reap has the app's facts and sets none of them, so the config takes no raw key for it (Obtainium)."""
    return mapping is not None and mapping.sets_nothing


def _takes(app: str, mapping: Mapping | None, facts: Facts, key: Key) -> str:
    """What you'd write for a key, or why reap takes none; that reap can't set one it knows no screen for, in a file adb can't write;
    and that the app never saves one it only reads."""
    written = _written(app, mapping, facts, key)
    if not _sets_nothing(mapping) and key.label is None and is_private(facts, key.file) and not written.startswith(_REFUSED):
        written += "; reap can't set it"
    return written + ("" if key.saved else "; the app reads it and never saves it")


def _written(app: str, mapping: Mapping | None, facts: Facts, key: Key) -> str:
    if key.file not in raw_files(facts):
        return f"{_REFUSED}: the app has a file of these for each {facts.places[key.file].scope.replace('_', ' ')}"
    if not _sets_nothing(mapping) and (why := raw_refusal(app, mapping, facts, key)) is not None:
        return f"{_REFUSED}: {why}"
    if key.secret:
        return "a secret" if _sets_nothing(mapping) else _SECRET
    if key.values is not None:
        return _choices(key)
    if key.type == "bool":
        words = bool_words(key)
        return ", ".join(word + (" (default)" if words and key.default == words[at] else "") for at, word in enumerate(("true", "false")))
    unit = f", {key.scale} for each 1 on the screen" if key.scale is not None else ""
    return _TAKES[key.type] + unit + (f" (default {key.default if key.type in ('int', 'float') else repr(key.default)})" if key.default is not None else "")


def _path(key: Key) -> str:
    """A key's path as `plan` prints it, but with a part that holds a `/` itself in quotes: you write it as one name."""
    return "/".join(f"'{part}'" if "/" in part else part for part in key.key)


def _place(key: Key) -> str:
    return " > ".join(key.menu_path or ()) + (": " if key.menu_path else "") + (key.label or "")


def _known(app: str, keys: tuple[Key, ...]) -> list[str]:
    """What the app's scan has of its keys and what it hasn't, over all of them and not only those listed."""
    counts = (
        ("the name on screen", "name on screen", sum(key.label is not None for key in keys)),
        ("the menu", "menu", sum(key.menu_path is not None for key in keys)),
        ("the choices", "choices", sum(key.values is not None for key in keys)),
    )
    some = [f"{what} of {'all' if count == len(keys) else count}" for what, _short, count in counts if count]
    none = [short for _what, short, count in counts if not count]
    lines = []
    if some:
        lines.append(f"Of {app}'s {len(keys)} keys, reap's scan has {_and(some, 'and')}.")
    if none:
        lines.append(f"reap's scan of {app} has no key's {_and(none, 'or')}.")
    return [*lines, "A key without choices shows the kind of value it takes."]


def _and(words: list[str], last: str) -> str:
    return words[0] if len(words) == 1 else f"{', '.join(words[:-1])} {last} {words[-1]}"


def listing(app: str, facts: Facts, mapping: Mapping | None, word: str | None = None) -> str:
    """The text of `reap config keys <app> [word]`: a line for each key, its file, key path, menu and name on screen, and what it
    takes, then what the scan hasn't got."""
    shown = []
    for key in facts.keys:
        place = _place(key)
        if word is None or any(word.casefold() in text.casefold() for text in (key.file, "/".join(key.key), _path(key), place)):
            shown.append((key.file, _path(key), place, _takes(app, mapping, facts, key)))
    goes = f"reap sets none of them, so the config takes no apps.{app}.raw" if _sets_nothing(mapping) else f"a key goes under apps.{app}.raw.<file>"
    total = f"{len(facts.keys)} key{'' if len(facts.keys) == 1 else 's'}"
    if word is not None and not shown:
        head = f"{app}: none of its {total} has {word!r} in its file, its name, its menu or its name on screen"
    elif word is not None:
        head = f"{app}: {len(shown)} of its {total} {'has' if len(shown) == 1 else 'have'} {word!r}; {goes}"
    else:
        head = f"{app}: {total}; {goes}"
    widths = [max((len(row[at]) for row in shown), default=0) for at in range(3)]
    rows = ["  ".join([*(row[at].ljust(widths[at]) for at in range(3) if widths[at]), row[3]]) for row in shown]
    notes = _known(app, facts.keys)
    private = sorted({row[0] for row in shown if is_private(facts, row[0])})
    if private and not _sets_nothing(mapping):
        notes.insert(0, f"{_and(private, 'and')} {'is' if len(private) == 1 else 'are'} in the app's own storage, which reap can't write: a key with a name on screen is yours to"
                        " set there, and `plan` lists it.")
    if any("{n}" in row[1] for row in shown):
        notes.insert(0, "{n} stands for a number: a key of a list names one entry.")
    return "\n".join([head, *(["", *rows] if rows else []), "", *notes])
