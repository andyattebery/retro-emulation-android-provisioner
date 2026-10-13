"""Which apps a device should have: its wanted apps (docs/topics/install.md#wanted-apps)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from reap.config.validate import is_package_name
from reap.pack.model import Pack, PackEntry, entry_from_source


@dataclass(frozen=True)
class Want:
    key: str
    kind: str
    entry: PackEntry | None
    expected_package: str | None
    hold: bool
    path: Path | None


def _expected(spec: dict[str, Any]) -> str | None:
    if spec.get("package"):
        return str(spec["package"])
    pack_id = str(spec.get("pack_id", ""))
    return pack_id if is_package_name(pack_id) else None


def wanted_apps(values: dict[str, Any], pack: Pack, extra_dir: Path) -> tuple[list[Want], list[str]]:
    apps = values["apps"]
    keys = {spec["emulator"] for spec in values["systems"].values() if spec.get("enabled")}
    keys |= {key for key, spec in apps.items() if spec.get("install")}
    keys.discard("obtainium")  # obtainium.install alone decides (docs/topics/obtainium.md#install)
    if values["obtainium"]["install"] and "obtainium" in apps:
        keys.add("obtainium")

    pack_wants, source_wants, problems = [], [], []
    for key in [k for k in apps if k in keys]:
        spec = apps[key]
        if "source" in spec:
            source_wants.append(Want(key, "source", entry_from_source(key, spec["source"]), _expected(spec), bool(spec.get("hold")), None))
            continue
        entry = pack.by_id(str(spec["pack_id"]))
        if entry is None:
            problems.append(f"{key}: pack {pack.tag} ({pack.variant}) has no entry {spec['pack_id']}")
            continue
        pack_wants.append(Want(key, "pack", entry, _expected(spec), bool(spec.get("hold")), None))

    extra_wants = [Want(p.name, "extra", None, None, False, p) for p in _extra_apks(extra_dir, problems)]
    return pack_wants + extra_wants + source_wants, problems


def _extra_apks(extra_dir: Path, problems: list[str]) -> list[Path]:
    """The folder's top-level `.apk` files in any case, not hidden ones, in the same order on every OS."""
    if not extra_dir.is_dir():
        return []
    try:
        entries = list(extra_dir.iterdir())
    except OSError as exc:
        problems.append(f"{extra_dir}: can't list the extra APKs ({exc.strerror or exc})")
        return []
    apks = [p for p in entries if p.is_file() and not p.name.startswith(".") and p.suffix.lower() == ".apk"]
    return sorted(apks, key=lambda p: (p.name.lower(), p.name))
