"""The `library` block of a config (docs/topics/library.md#what-you-write): the words it may use, and what a merged one
comes to. The defaults are here and not in the built-in data, which holds no `library`: a config without the block never
starts a command."""

from __future__ import annotations

import os
import shlex
from dataclasses import dataclass
from typing import Any

KINDS = ("games", "system_files", "artwork")
STORAGES = ("card", "internal")
KEEP_FREE = 10  # GB left free on a storage your config gives no number for


@dataclass(frozen=True)
class Library:
    """How a device's library is copied: the copy tool's `command` in words, the kinds to copy, and the GB each storage keeps
    free."""

    command: tuple[str, ...]
    copy: tuple[str, ...]
    keep_free: dict[str, int | float]


def command_words(command: str) -> tuple[str, ...]:
    """A command line in words, as a shell splits one, with `~` for your home folder. ValueError for a quote left open."""
    return tuple(os.path.expanduser(word) for word in shlex.split(command))


def library_of(values: dict[str, Any]) -> Library | None:
    """A merged config's `library`; None where it names no command, and nothing is then asked or copied."""
    block = values.get("library") or {}
    if "command" not in block:
        return None
    kept = block.get("keep_free") or {}
    return Library(
        command_words(block["command"]), tuple(block.get("copy", KINDS)), {name: kept.get(name, KEEP_FREE) for name in STORAGES},
    )
