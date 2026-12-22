"""The folder table, reap/data/folders.json: each system id's folder under the ROM folder, written and refused the way
the stored scan is."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from reap.appdata.common import _json, _lines, _record, _text_field, _write_atomic
from reap.errors import ConfigError

# The folder table: each system id's folder under the ROM folder, in data/folders.json, imported from a layout file.
FOLDERS_FORMAT = 1


@dataclass(frozen=True)
class Folders:
    """The folder table: each system id's folder under the ROM folder, with the layout file it was imported from (its
    stem: `esde`) and that layout's own `reviewed` record, kept as the layout wrote it. data/folders.json holds it;
    `reap-scan folders import` writes it, and Apps.folders gives the table to the settings step."""

    layout: str
    reviewed: dict[str, Any]
    folders: dict[str, str]

    def __post_init__(self) -> None:
        _text_field("layout", self.layout)
        if not isinstance(self.reviewed, dict):
            raise ValueError(f"reviewed: expected a map, not {self.reviewed!r}")
        if not isinstance(self.folders, dict):
            raise ValueError(f"folders: expected a map, not {self.folders!r}")
        for system, folder in self.folders.items():
            if not isinstance(system, str) or not system:
                raise ValueError(f"folders: a system id is non-empty text, not {system!r}")
            if not isinstance(folder, str) or not folder:
                raise ValueError(f"folders: {system}: the folder is non-empty text, not {folder!r}")
            if "/" in folder:
                raise ValueError(f"folders: {system}: {folder} is one folder, with no /")


def dump_folders(f: Folders) -> str:
    """The table as data/folders.json holds it: format, source, then one folder per line sorted by system id, so that
    a diff shows exactly what changed."""
    folders = [f"{_json(system)}: {_json(folder)}" for system, folder in sorted(f.folders.items())]
    lines = [
        "{",
        f'  "format": {FOLDERS_FORMAT},',
        f'  "source": {_json({"layout": f.layout, "reviewed": f.reviewed})},',
        '  "folders": {',
        *_lines(folders),
        "  }",
        "}",
    ]
    return "\n".join(lines) + "\n"


def save_folders(data_dir: Path, f: Folders) -> None:
    _write_atomic(Path(data_dir) / "folders.json", dump_folders(f))


def load_folders(data_dir: Path) -> Folders | None:
    """The table in <data_dir>/folders.json, or None when there's no such file. A file that isn't exactly what
    dump_folders writes for its table is refused, as load_controller refuses a hand-edited models file."""
    path = Path(data_dir) / "folders.json"
    if not path.exists():
        return None
    try:
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)
    except (OSError, ValueError) as exc:
        raise ConfigError(f"{path}: not readable JSON ({exc})") from exc
    try:
        if not isinstance(data, dict):
            raise ValueError(f"expected a map, not {data!r}")
        if data.get("format") != FOLDERS_FORMAT:
            raise ValueError(f"format {data.get('format')!r} isn't {FOLDERS_FORMAT}; import the layout again")
        _record(data, "", ("format", "source", "folders"))
        source = _record(data["source"], "source", ("layout", "reviewed"))
        folders = Folders(source["layout"], source["reviewed"], data["folders"])
    except ValueError as exc:
        raise ConfigError(f"{path}: {exc}") from exc
    if dump_folders(folders) != text:
        raise ConfigError(f"{path}: not exactly what import writes, so it was edited by hand; import the layout again")
    return folders
