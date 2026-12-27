"""Folders written with `card:`, on the device's SD card (docs/topics/settings.md#a-folder-on-the-sd-card)."""

from __future__ import annotations

from dataclasses import replace

from reap.appdata import on_the_card
from reap.config.resolve import Resolved
from reap.device.adb import DeviceLike
from reap.device.facts import removable_volumes
from reap.errors import ConfigError


def put_on_card(resolved: Resolved, device: DeviceLike) -> Resolved:
    """The config with each folder written with `card:` as its path on the device's SD card, so nothing after this has to know of
    `card:`. The device is asked for its card only when there is such a folder. ConfigError, naming the keys, where it has no one card."""
    written = _written(resolved.values)
    if not written:
        return resolved
    keys = ", ".join(f"{'.'.join(path)} ({value})" for path, value in written.items())
    card = card_root(device, keys, "give the folder another path in a profile for this device")
    for path, value in written.items():
        holder = resolved.values
        for key in path[:-1]:
            holder = holder[key]
        holder[path[-1]] = f"{card}/{on_the_card(value)}"
    return replace(resolved, on_card=written)


def card_root(device: DeviceLike, keys: str, instead: str) -> str:
    """The folder of the device's SD card, its one removable volume. ConfigError where there is none or more than one, or no folder of it:
    `keys` is what in the config needs the card, and `instead` what you can do other than put one in or take one out."""
    volumes = removable_volumes(device)
    if len(volumes) > 1:
        each = " and ".join(volume.path or f"one that is {volume.state}" for volume in volumes)
        raise ConfigError(f"{keys}: this device has {len(volumes)} removable volumes, {each}, and reap doesn't guess"
                          f" which is the card: take one out, or {instead}")
    if not volumes:
        why = "this device has no SD card"
    elif (path := volumes[0].path) is None:
        why = f"Android has this device's SD card as {volumes[0].state}, with no folder reap can use"
    elif not device.exists(path):
        why = f"there is no {path}, though Android has that volume mounted: it may be a USB stick, which apps can't reach as they do a card"
    else:
        return path
    raise ConfigError(f"{keys}: {why}. Put a card in, or {instead}")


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
