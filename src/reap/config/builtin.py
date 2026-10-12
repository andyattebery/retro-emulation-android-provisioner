"""The data reap ships with: waterfall tiers 1-3 (docs/topics/defaults.md)."""

from __future__ import annotations

from dataclasses import dataclass
from importlib import resources
from typing import Any

import yaml

from reap.config.validate import validate_layer


@dataclass(frozen=True)
class Builtin:
    defaults: dict[str, Any]
    profiles: list[dict[str, Any]]


def _read(name: str) -> Any:
    text = (resources.files("reap") / "data" / name).read_text(encoding="utf-8")
    return yaml.safe_load(text)


def load_builtin() -> Builtin:
    defaults = _read("defaults.yaml")
    profiles = _read("profiles.yaml")["profiles"]
    validate_layer(defaults, "built-in defaults.yaml", user=False, system_ids=None)
    validate_layer({"profiles": profiles}, "built-in profiles.yaml", user=False, system_ids=set(defaults["systems"]))
    return Builtin(defaults=defaults, profiles=profiles)


def system_ids(builtin: Builtin) -> set[str]:
    return set(builtin.defaults["systems"])
