"""Your system files (BIOS, firmware and disk images), and how each reaches the app that needs it
(docs/topics/writing.md#system-files), for the settings step. Until a mapping says what a place needs, `plan` says where
the app expects them."""

from __future__ import annotations

from reap.settings.files import AppWork, Reads
from reap.settings.places import SYSTEM_PURPOSES, system_files


def _system_files(reads: Reads, work: AppWork) -> None:
    """The one note for the app's system-files places."""
    places = [name for name, place in reads.facts.places.items() if place.purpose in SYSTEM_PURPOSES]
    if places:
        work.notes.append(system_files(work.key, [reads.located(name) for name in places]).text)
