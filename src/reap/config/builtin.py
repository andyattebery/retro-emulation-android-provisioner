"""The data reap ships with: waterfall tiers 1-3 (docs/topics/defaults.md)."""

from __future__ import annotations

from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import Any

import yaml

from reap.appdata import Apps, Setting, load_settings
from reap.config.validate import validate_layer


@dataclass(frozen=True)
class Builtin:
    defaults: dict[str, Any]
    profiles: list[dict[str, Any]]
    settings: dict[str, Setting] = field(default_factory=load_settings)
    apps: Apps = field(default_factory=Apps)


def _read(name: str, data: Path | None) -> Any:
    source = data / name if data is not None else resources.files("reap") / "data" / name
    return yaml.safe_load(source.read_text(encoding="utf-8"))


def load_builtin(data: Path | None = None) -> Builtin:
    """The built-in data from `data` when given (a test's own data/, with its apps/), else from the package."""
    defaults = _read("defaults.yaml", data)
    profiles = _read("profiles.yaml", data)["profiles"]
    settings = load_settings(data / "settings.json" if data is not None else None)
    apps = Apps(data / "apps" if data is not None else None, settings)
    validate_layer(defaults, "built-in defaults.yaml", user=False, system_ids=None, settings=settings, apps=apps)
    validate_layer(
        {"profiles": profiles},
        "built-in profiles.yaml",
        user=False,
        system_ids=set(defaults["systems"]),
        settings=settings,
        apps=apps,
    )
    return Builtin(defaults=defaults, profiles=profiles, settings=settings, apps=apps)


def system_ids(builtin: Builtin) -> set[str]:
    return set(builtin.defaults["systems"])
