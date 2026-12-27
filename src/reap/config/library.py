"""The `library` block of a config (docs/topics/library.md#what-you-write): the words it may use, and what a merged one
comes to. The defaults are here and not in the built-in data, which holds no `library`: a config without the block never
starts a command."""

from __future__ import annotations

import os
import shlex
from dataclasses import dataclass, field
from typing import Any

KINDS = ("games", "system_files", "artwork")
STORAGES = ("card", "internal")
KEEP_FREE = 10  # GB left free on a storage your config gives no number for
NO_GAMES = "none"  # the set that leaves a system's games out
ARTWORK_FOLDER = "ES-DE/downloaded_media"  # where a copy tool puts artwork on a storage: what `library.artwork` points ES-DE at


@dataclass(frozen=True)
class Library:
    """How a device's library is copied: the copy tool's `command` in words, the kinds to copy, the GB each storage keeps
    free, the storage you want the artwork on (None: wherever ES-DE keeps it), and the set you picked of a system's games."""

    command: tuple[str, ...]
    copy: tuple[str, ...]
    keep_free: dict[str, int | float]
    artwork: str | None = None
    sets: dict[str, str] = field(default_factory=dict)

    def without_games(self, system: str) -> bool:
        """Whether your config leaves a system's games out."""
        return self.sets.get(system, "").casefold() == NO_GAMES


def command_words(command: str) -> tuple[str, ...]:
    """A command line in words, as a shell splits one, with `~` for your home folder. ValueError for a quote left open."""
    return tuple(os.path.expanduser(word) for word in shlex.split(command))


def library_of(values: dict[str, Any]) -> Library | None:
    """A merged config's `library`; None where it names no command, and nothing is then asked or copied."""
    block = values.get("library") or {}
    if "command" not in block:
        return None
    kept = block.get("keep_free") or {}
    sets = {system: spec["library"]["set"] for system, spec in (values.get("systems") or {}).items() if "set" in (spec.get("library") or {})}
    return Library(
        command_words(block["command"]), tuple(block.get("copy", KINDS)), {name: kept.get(name, KEEP_FREE) for name in STORAGES},
        block.get("artwork"), sets,
    )
