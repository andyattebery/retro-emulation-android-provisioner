"""The accounts your config names, `accounts.<name>` (docs/topics/writing.md#an-account), for the settings step: each part looked up and put in
the key that an app's mapping gives it. Which accounts an app takes, and where, is its mapping's `accounts` block's to say."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from reap.appdata import KeyRef, Mapping, StoredScan, find_key
from reap.config.secrets import NONE
from reap.settings.raw import secret_value
from reap.settings.wanted import KeyChange, Note


def _own(raw: dict[str, dict], ref: KeyRef) -> Any:
    """What the config's `apps.<app>.raw` says for a key; None where it says nothing."""
    value: Any = raw.get(ref.file)
    for name in ref.key:
        value = value.get(name) if isinstance(value, dict) else None
    return value


def accounts_wanted(
    app: str, mapping: Mapping, stored: StoredScan | None, accounts: dict[str, dict[str, str]], raw: dict[str, dict],
    found: dict[str, dict], look_up: Callable[[str], str],
) -> tuple[list[KeyChange | Note], list[str]]:
    """What the accounts of a merged config ask of `app`, and a problem for each part that can't be had or that its file can't hold, which
    names the part and never the value: no part of that account is then wanted. A part whose key `raw` names is the app's own key's to
    set, so it isn't looked up. Where that key says `none`, or isn't in `found`, `raw` with its secrets looked up (`with_secrets`, which has
    the problem), no part is wanted either: the app would have one account's name and another's password."""
    items: list[KeyChange | Note] = []
    problems: list[str] = []
    for name, parts in mapping.accounts.items():
        line, given = f"accounts.{name}", accounts.get(name) or {}
        changes, wrong, whole = [], [], True
        for part, ref in parts.items():
            if given.get(part, NONE) == NONE:
                continue
            shown = "/".join(ref.key)
            if (own := _own(raw, ref)) is not None:
                got = _own(found, ref) is not None
                whole = whole and got
                if got:
                    items.append(Note(f"{app} {line}: apps.{app}.raw sets {shown} instead"))
                elif own == NONE:
                    items.append(Note(f"{app} {line}: no part is written, since apps.{app}.raw leaves {shown} as {app} has it"))
                continue
            key = find_key(stored.facts, ref.file, ref.key)
            value, why = secret_value(key, stored.facts.places[ref.file].format, given[part], look_up)
            if why is None:
                changes.append(KeyChange(ref.file, ref.key, value, line, why=line))
            else:
                wrong.append(f"{app}: {line}.{part}: {why}")
        problems += wrong
        if whole and not wrong:
            items += changes
    return items, problems
