"""The folder table's import: each of reap's systems and its folder under the ROM folder, read from a layout file such
as copy-library's layouts/esde.json (docs/topics/scanning.md#the-folder-table).

reap reads the layout itself rather than through copy-library, with the checks it needs: the file is a JSON object
holding systems, label and reviewed; its systems are exactly reap's; each gives one ROM folder. A folder is then
checked against a frontend's stored scan, whose systems are named for their folders."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from reap.appdata import Folders, StoredScan
from reap.errors import ScanError

_FIELDS = ("systems", "label", "reviewed")  # what reap reads of a layout; the rest is copy-library's


def _layout(path: Path) -> dict[str, Any]:
    """The layout's JSON object, holding the fields reap reads in the shape it reads them; a ScanError names what's
    wrong otherwise."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ScanError(f"{path}: not readable JSON ({exc})") from exc
    if not isinstance(data, dict):
        raise ScanError(f"{path}: expected a JSON object, not a {type(data).__name__}")
    if missing := [name for name in _FIELDS if name not in data]:
        raise ScanError(f"{path}: needs {', '.join(missing)}")
    if not isinstance(data["label"], str) or not data["label"]:
        raise ScanError(f"{path}: label: expected non-empty text, not {data['label']!r}")
    reviewed = data["reviewed"]
    if not isinstance(reviewed, dict) or not isinstance(reviewed.get("release"), str):
        raise ScanError(f"{path}: reviewed: expected a map holding release as text, not {reviewed!r}")
    if not isinstance(data["systems"], dict):
        raise ScanError(f"{path}: systems: expected a map, not {data['systems']!r}")
    return data


def read_layout(path: Path, systems: set[str]) -> Folders:
    """The folder table in the layout at `path`: each of `systems` (reap's system ids) and its ROM folder, with the
    layout's stem and its `reviewed` record. A layout whose systems aren't exactly `systems`, or that gives a system
    anything but one folder, is refused: the table holds one folder for each of reap's systems."""
    data = _layout(path)
    given = set(data["systems"])
    if given != systems:
        differ = [f"{word} {', '.join(sorted(names))}" for word, names in (("missing", systems - given), ("extra", given - systems)) if names]
        raise ScanError(f"{path}: systems aren't reap's: {'; '.join(differ)}")
    found = {}
    for system, entry in data["systems"].items():
        if not isinstance(entry, dict):
            raise ScanError(f"{path}: systems.{system}: expected a map, not {entry!r}")
        rom_dirs = entry.get("rom_dirs")
        if not isinstance(rom_dirs, list) or len(rom_dirs) != 1 or not isinstance(rom_dirs[0], str):
            raise ScanError(f"{path}: systems.{system}: rom_dirs is a list of one folder, not {rom_dirs!r}")
        found[system] = rom_dirs[0]
    try:
        return Folders(Path(path).stem, data["reviewed"], found)
    except ValueError as exc:
        raise ScanError(f"{path}: {exc}") from None


def layout_label(path: Path) -> str:
    """The layout's own name for itself (`ES-DE`), for the import's report."""
    return _layout(path)["label"]


def check_against_scan(folders: Folders, stored: StoredScan | None) -> list[str]:
    """Each folder of the table that is no system's folder in the frontend's stored scan, as a problem; [] with no
    stored scan. A stored scan that lists no systems is one problem: it isn't a frontend's, so it checks nothing."""
    if stored is None:
        return []
    if stored.facts.systems is None:
        return [f"{stored.app}'s stored scan lists no systems, so it can't check the folders"]
    known = {system.folder for system in stored.facts.systems.values()}
    return [f"{system}: {folder} isn't a system of {stored.app}" for system, folder in sorted(folders.folders.items()) if folder not in known]
