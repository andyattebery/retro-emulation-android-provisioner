"""Folders written with `card:`, on the device's SD card (docs/topics/settings.md#a-folder-on-the-sd-card)."""

from __future__ import annotations

from dataclasses import replace

from reap.appdata import on_the_card
from reap.config.resolve import Resolved
from reap.device.adb import DeviceLike
from reap.device.facts import Volume, removable_volumes
from reap.errors import ConfigError


def put_on_card(resolved: Resolved, device: DeviceLike) -> Resolved:
    """The config with each folder written with `card:` as its path on the device's SD card, so nothing after this has to know of
    `card:`. The device is asked for its card only when there is such a folder. ConfigError, naming the keys, where it has no one card."""
    written = _written(resolved.values)
    if not written:
        return resolved
    card = _card(resolved, removable_volumes(device), written)
    for path, value in written.items():
        holder = resolved.values
        for key in path[:-1]:
            holder = holder[key]
        holder[path[-1]] = f"{card}/{on_the_card(value)}"
    return replace(resolved, on_card=written)


def card_notes(resolved: Resolved) -> list[str]:
    """What `plan` and `by-hand` say of each folder `card:` put on the card."""
    return [f"{'.'.join(path)} is {_at(resolved.values, path)}, from {value}" for path, value in resolved.on_card.items()]


def _at(values: dict, path: tuple[str, ...]) -> str:
    for key in path:
        values = values[key]
    return values


def _written(values: dict) -> dict[tuple[str, ...], str]:
    """Each `folders.*` value of the merged config written with `card:`, the device's and each app's, by its path."""
    levels = [((), values), *((("apps", app), spec) for app, spec in (values.get("apps") or {}).items())]
    return {
        (*level, "settings", "folders", leaf): value
        for level, spec in levels for leaf, value in ((spec.get("settings") or {}).get("folders") or {}).items()
        if on_the_card(value) is not None
    }


def _card(resolved: Resolved, volumes: tuple[Volume, ...], written: dict[tuple[str, ...], str]) -> str:
    """The folder of the one removable volume that is mounted."""
    mounted = [volume.path for volume in volumes if volume.path is not None]
    if len(mounted) == 1:
        return mounted[0]
    keys = ", ".join(f"{'.'.join(path)} ({value})" for path, value in written.items())
    if mounted:
        raise ConfigError(f"{keys}: this device has {len(mounted)} removable volumes, {' and '.join(mounted)}, and reap doesn't guess"
                          " which is the card: take one out, or write the folder's whole path")
    states = ", ".join(dict.fromkeys(volume.state for volume in volumes))
    why = f"Android has this device's SD card as {states}, not mounted" if states else "this device has no SD card"
    raise ConfigError(f"{keys}: {why}. Put a card in, or give the folder a path on internal storage in a profile for this device")
