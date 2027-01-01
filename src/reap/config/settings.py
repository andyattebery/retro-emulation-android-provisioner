"""reap's settings and an app's own keys in a resolved config (docs/topics/settings.md): the value each setting
takes for one app, core or system, and the secrets a config names."""

from __future__ import annotations

from collections.abc import Collection
from typing import Any, Iterator, NamedTuple

from reap.appdata import Apps, Setting, find_key
from reap.config.resolve import Resolved
from reap.config.secrets import NONE, SECRET_KEYS


class InEffect(NamedTuple):
    """The value a setting takes: `where` it's from (systems.<system>.settings, cores.<core>.settings, apps.<app>.settings
    or settings), and whether one of your own tiers set it, not a built-in one."""

    value: Any
    where: str
    yours: bool


def effective(
    resolved: Resolved,
    settings: dict[str, Setting],
    *,
    app: str | None = None,
    core: str | None = None,
    system: str | None = None,
) -> dict[str, InEffect]:
    """Every setting that isn't device-wide, by name, with the value it takes: among the values your own tiers set for it,
    the one from the most specific of systems.<system>.settings, cores.<core>.settings, apps.<app>.settings and settings;
    where you set none, the same among the built-in ones (docs/topics/settings.md#overrides-for-one-app-core-or-system). A
    level whose name is None is skipped; a setting with no value anywhere is left out."""
    levels: list[tuple[str, ...]] = [
        (section, name, "settings") for section, name in (("systems", system), ("cores", core), ("apps", app)) if name is not None
    ]
    levels.append(("settings",))
    got: dict[str, InEffect] = {}
    for setting in settings.values():
        if setting.device_wide:
            continue
        paths = [level + (setting.group, setting.leaf) for level in levels]
        found = [
            InEffect(value, ".".join(path[:-2]), path in resolved.yours)
            for path in paths if (value := _at(resolved.values, path)) is not None
        ]
        if found:
            got[setting.name] = next((each for each in found if each.yours), found[0])
    return got


def effective_options(
    resolved: Resolved, names: Collection[str], core: str, system: str | None = None
) -> dict[str, InEffect]:
    """Each option of a core that the config names, for the core or for one `system` on it, with the value it takes: the system's own
    over the core's, and any of yours over a built-in one, as for a setting (docs/topics/settings.md#a-cores-options). `names` are the
    options the core has, so one of another core's is left out."""
    levels = [("systems", system, "options")] if system is not None else []
    levels.append(("cores", core, "options"))
    got: dict[str, InEffect] = {}
    for name in dict.fromkeys(name for level in levels for name in _at(resolved.values, level) or {} if name in names):
        found = [
            InEffect(value, ".".join(level), (*level, name) in resolved.yours)
            for level in levels if (value := _at(resolved.values, (*level, name))) is not None
        ]
        got[name] = next((each for each in found if each.yours), found[0])
    return got


def _at(values: Any, path: tuple[str, ...]) -> Any:
    """What `values` holds at `path`; None where a key on it is missing or isn't a map."""
    for key in path:
        if not isinstance(values, dict) or key not in values:
            return None
        values = values[key]
    return values


def _leaf_paths(values: dict, prefix: tuple[str, ...] = ()) -> Iterator[tuple[str, ...]]:
    """Every leaf's path, as `config show` walks them: a non-empty map is gone into, anything else is a leaf."""
    for name, value in values.items():
        if isinstance(value, dict) and value:
            yield from _leaf_paths(value, prefix + (name,))
        else:
            yield prefix + (name,)


def named_secrets(values: dict, apps: Apps) -> dict[tuple[str, ...], str]:
    """Each secret a tier or a merged config names (docs/topics/configuration.md#secrets), by the path of its key:
    `secret:…`, `env:…` or `command:…`. A key that says `none` names none."""
    accounts = values.get("accounts") or {}
    named: dict[tuple[str, ...], str] = {path: value for path in SECRET_KEYS if (value := _at(values, path)) not in (None, NONE)}
    named |= {("accounts", name, part): value for name, parts in accounts.items() for part, value in parts.items() if value != NONE}
    for app, spec in (values.get("apps") or {}).items():
        raw = spec.get("raw") if isinstance(spec, dict) else None
        if not isinstance(raw, dict) or (stored := apps.stored(app)) is None:
            continue
        for file, keys in raw.items():
            if not isinstance(keys, dict):
                continue
            for path in _leaf_paths(keys):
                key = find_key(stored.facts, file, path)
                if key is not None and key.secret and (value := _at(keys, path)) != NONE:
                    named[("apps", app, "raw", file) + path] = value
    return named
