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


@dataclass(frozen=True)
class Problem:
    """A problem `plan` prints. `key` names the wanted app it stops, or is None when it belongs to no one app."""

    text: str
    key: str | None = None

    def __str__(self) -> str:
        return self.text


def _expected(spec: dict[str, Any]) -> str | None:
    if spec.get("package"):
        return str(spec["package"])
    pack_id = str(spec.get("pack_id", ""))
    return pack_id if is_package_name(pack_id) else None


def from_extras_only(spec: dict[str, Any]) -> bool:
    """An app with a `package` and neither a `pack_id` nor a `source`: it comes only from extra-apks/."""
    return "package" in spec and "pack_id" not in spec and "source" not in spec


def wanted_keys(values: dict[str, Any]) -> list[str]:
    """The apps the device wants, in catalog order: each enabled system's emulator, and each app with `install`."""
    keys = {spec["emulator"] for spec in values["systems"].values() if spec.get("enabled")}
    return [key for key, spec in values["apps"].items() if key in keys or spec.get("install")]


def catalog_packages(apps: dict[str, Any]) -> dict[str, tuple[str, bool]]:
    """Each catalog app's expected package, mapped to its key and its hold: what an extra APK with that package takes
    on when no wanted app has it."""
    got: dict[str, tuple[str, bool]] = {}
    for key, spec in apps.items():
        package = _expected(spec)
        if package is not None:
            got.setdefault(package, (key, bool(spec.get("hold"))))
    return got


def wanted_apps(values: dict[str, Any], pack: Pack, extra_dir: Path) -> tuple[list[Want], list[Problem]]:
    """The wanted pack apps' Wants, then every extra APK's, then the wanted source apps'. An app that comes only from
    extra-apks/ has no Want of its own: the apps step finds its extra by package, once it has read the files."""
    apps = values["apps"]
    pack_wants, source_wants, problems = [], [], []
    for key in wanted_keys(values):
        spec = apps[key]
        if from_extras_only(spec):
            continue
        if "source" in spec:
            source_wants.append(Want(key, "source", entry_from_source(key, spec["source"]), _expected(spec), bool(spec.get("hold")), None))
            continue
        entry = pack.by_id(str(spec["pack_id"]))
        if entry is None:
            problems.append(Problem(f"{key}: pack {pack.tag} has no entry {spec['pack_id']}", key))
            continue
        pack_wants.append(Want(key, "pack", entry, _expected(spec), bool(spec.get("hold")), None))

    try:
        extras = extra_apk_files(extra_dir)
    except OSError as exc:
        problems.append(Problem(f"{extra_dir}: can't list the extra APKs ({exc.strerror or exc})"))
        extras = []
    extra_wants = [Want(p.name, "extra", None, None, False, p) for p in extras]
    return pack_wants + extra_wants + source_wants, problems


def extra_apk_files(extra_dir: Path) -> list[Path]:
    """The folder's top-level `.apk` files in any case, not hidden ones, in the same order on every OS.

    No folder means no files. A folder that can't be listed raises OSError.
    """
    if not extra_dir.is_dir():
        return []
    apks = [p for p in extra_dir.iterdir() if p.is_file() and not p.name.startswith(".") and p.suffix.lower() == ".apk"]
    return sorted(apks, key=lambda p: (p.name.lower(), p.name))
