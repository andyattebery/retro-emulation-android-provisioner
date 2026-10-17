"""reap's settings and an app's own keys in a resolved config (docs/topics/settings.md): the value each setting
takes for one app, core or system, and which raw keys are secret."""

from __future__ import annotations

from typing import Any, Iterator

from reap.appdata import Apps, Setting, find_key


def effective(
    values: dict,
    settings: dict[str, Setting],
    *,
    app: str | None = None,
    core: str | None = None,
    system: str | None = None,
) -> dict[str, tuple[Any, str]]:
    """Every setting that isn't device-wide, by name, as `(value, where)`: `where` is the most specific of
    systems.<system>.settings, cores.<core>.settings, apps.<app>.settings and settings that holds a value for it
    (docs/topics/settings.md#overrides-for-one-app-core-or-system). A source whose name is None is skipped; a
    setting with no value anywhere is left out."""
    sources: list[tuple[str, dict]] = []
    for section, name in (("systems", system), ("cores", core), ("apps", app)):
        if name is None:
            continue
        entries = values.get(section)
        entry = entries.get(name) if isinstance(entries, dict) else None
        source = entry.get("settings") if isinstance(entry, dict) else None
        if isinstance(source, dict):
            sources.append((f"{section}.{name}.settings", source))
    if isinstance(values.get("settings"), dict):
        sources.append(("settings", values["settings"]))
    got: dict[str, tuple[Any, str]] = {}
    for setting in settings.values():
        if setting.device_wide:
            continue
        for where, source in sources:
            group = source.get(setting.group, {})
            value = group.get(setting.leaf) if isinstance(group, dict) else None
            if value is not None:
                got[setting.name] = (value, where)
                break
    return got


def _leaf_paths(values: dict, prefix: tuple[str, ...] = ()) -> Iterator[tuple[str, ...]]:
    """Every leaf's path, as `config show` walks them: a non-empty map is gone into, anything else is a leaf."""
    for name, value in values.items():
        if isinstance(value, dict) and value:
            yield from _leaf_paths(value, prefix + (name,))
        else:
            yield prefix + (name,)


def secret_paths(values: dict, apps: Apps) -> set[tuple[str, ...]]:
    """The leaf paths under apps.<app>.raw.<file> whose key the app's stored scan marks secret, so `config show`
    prints (secret) for them (docs/topics/settings.md#an-apps-own-keys)."""
    secret: set[tuple[str, ...]] = set()
    for app, spec in (values.get("apps") or {}).items():
        raw = spec.get("raw") if isinstance(spec, dict) else None
        if not isinstance(raw, dict) or (stored := apps.stored(app)) is None:
            continue
        for file, keys in raw.items():
            if not isinstance(keys, dict):
                continue
            for path in _leaf_paths(keys):
                key = find_key(stored.facts, file, path)
                if key is not None and key.secret:
                    secret.add(("apps", app, "raw", file) + path)
    return secret
