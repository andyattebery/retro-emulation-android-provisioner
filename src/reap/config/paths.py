"""Paths on a device (docs/topics/settings.md#folders): one of yours resolved under `device.storage`, and a folder as reap
writes it and as it compares it."""

from __future__ import annotations

import re
from typing import Any

from reap.appdata import no_folder, on_the_card, text

PRIMARY = "/storage/emulated/0"  # the primary volume, internal storage
_PRIMARY_ROOTS = (PRIMARY, "/sdcard")


def absolute(storage: str, folder: str) -> str:
    """A path of yours on the device: relative to `device.storage` unless it starts with `/`, without trailing slashes (the
    folder's or the storage's), so it compares equal to the same folder found on the device. One still written with `card:` is a
    mistake in reap: it would be taken for a folder of that name."""
    if on_the_card(folder) is not None:
        raise ValueError(f"{folder}: reap.config.card.put_on_card hasn't been given this config")
    folder = folder.rstrip("/") or folder
    return folder if folder.startswith("/") else f"{storage.rstrip('/')}/{folder}"


def your_folder(storage: str, value: Any) -> str | None:
    """A `folders.*` value on the device, as `absolute` gives it; None for `none`, which leaves the folder where the app
    keeps it (docs/topics/settings.md#folders)."""
    return None if no_folder(value) else absolute(storage, text(value))


def volume_of(path: str) -> str:
    """`primary` for a path on the primary volume, `removable` for anything else."""
    return "primary" if any(path == root or path.startswith(root + "/") for root in _PRIMARY_ROOTS) else "removable"


def plain(folder: str) -> str:
    """A folder as reap writes it, so two names for one are equal: a key can say `/sdcard`, end in a slash, or have two in
    a row."""
    folder = re.sub("/+", "/", folder).rstrip("/")
    return PRIMARY + folder.removeprefix("/sdcard") if f"{folder}/".startswith("/sdcard/") else folder


def alike(path: str) -> str:
    """A path as reap compares it, equal for any of its names: as `plain` writes it, and without case, as in Android's
    shared storage."""
    return plain(path).casefold()
