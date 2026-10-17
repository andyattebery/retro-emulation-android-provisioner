"""reap's settings and an app's own keys in a resolved config (docs/topics/settings.md): which raw keys are secret."""

from __future__ import annotations

from typing import Iterator

from reap.appdata import Apps, find_key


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
