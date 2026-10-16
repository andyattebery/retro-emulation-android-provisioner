"""What reap did to one device: var/devices/<serial>/state.json (docs/topics/install.md#state-and-cache)."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

EMPTY = {"pack": None, "apps": {}, "cores": {}, "retroarch": {}, "obtainium_import": None}


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write_json_atomic(path: Path, data, *, indent: int | None = 2) -> None:
    """Write a temporary file next to `path`, then rename it over `path`."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=indent, sort_keys=True), encoding="utf-8")
    os.replace(tmp, path)


class DeviceState:
    def __init__(self, path: Path, data: dict):
        self.path = Path(path)
        self.data = data

    @classmethod
    def load(cls, path: Path) -> DeviceState:
        """Raises OSError or ValueError when the file can't be read or isn't a JSON object. The caller turns that
        into a ReapError: reap.errors is in this module's layer, so it can't be imported here."""
        path = Path(path)
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        if not isinstance(data, dict):
            raise ValueError("not a JSON object")
        for section in ("pack", "obtainium_import"):
            # A file from while the pack had two files also names the variant. It's ignored and goes with the next write.
            if isinstance(data.get(section), dict):
                data[section].pop("variant", None)
        return cls(path, {**json.loads(json.dumps(EMPTY)), **data})

    def record_pack(self, tag: str) -> None:
        self.data["pack"] = {"tag": tag}

    def record_app(
        self, package: str, key: str, version_code: int, version_name: str, sha256: str, source_url: str | None
    ) -> None:
        self.data["apps"][package] = {
            "key": key,
            "version_code": version_code,
            "version_name": version_name,
            "source_url": source_url,
            "sha256": sha256,
            "installed_at": now(),
        }

    def record_core(self, core: str, build: str, crc: str) -> None:
        self.data["cores"][core] = {"build": build, "crc": crc, "installed_at": now()}

    def record_obtainium_import(self, tag: str, first_install_time: str | None) -> None:
        """`first_install_time` is Obtainium's, from dumpsys; None when dumpsys didn't find Obtainium."""
        self.data["obtainium_import"] = {
            "tag": tag,
            "obtainium_first_install_time": first_install_time,
            "sent_at": now(),
        }

    def save(self) -> None:
        write_json_atomic(self.path, self.data)
