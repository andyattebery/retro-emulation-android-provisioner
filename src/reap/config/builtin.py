"""The data reap ships with: waterfall tiers 1-3 and the system sets (docs/topics/defaults.md)."""

from __future__ import annotations

from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import Any

import yaml

from reap.appdata import Apps, Setting, controller_json, data_dir, load_model, load_settings, screen_json
from reap.config.validate import check_system_sets, validate_layer
from reap.errors import ConfigError


@dataclass(frozen=True)
class Builtin:
    defaults: dict[str, Any]
    profiles: list[dict[str, Any]]
    settings: dict[str, Setting] = field(default_factory=load_settings)
    apps: Apps = field(default_factory=Apps)
    system_sets: dict[str, list[str]] = field(default_factory=dict)


def _read(name: str, data: Path | None) -> Any:
    source = data / name if data is not None else resources.files("reap") / "data" / name
    return yaml.safe_load(source.read_text(encoding="utf-8"))


def _attach_models(profiles: list[dict[str, Any]], models: Path) -> None:
    """Each models/<profile>.json, as its profile's `controller:` and `screen:` blocks (docs/topics/defaults.md#model-profiles).
    A block that is null in the file isn't attached."""
    by_name = {profile.get("name"): profile for profile in profiles if isinstance(profile, dict)}
    for path in sorted(models.glob("*.json")):
        model = load_model(models, path.stem)
        if model.profile not in by_name:
            raise ConfigError(f"models/{path.name}: no built-in profile named {model.profile}")
        if model.profile != path.stem:
            raise ConfigError(f"models/{path.name}: it is {model.profile}'s, not {path.stem}'s")
        profile = by_name[model.profile]
        for name, block, as_json in (("controller", model.controller, controller_json), ("screen", model.screen, screen_json)):
            if name in profile:
                raise ConfigError(f"built-in profiles.yaml: {model.profile}'s {name} facts live in models/{path.name}")
            if block is not None:
                profile[name] = as_json(block)


def load_builtin(data: Path | None = None) -> Builtin:
    """The built-in data from `data` when given (a test's own data/, with its apps/ and models/), else from the
    package."""
    defaults = _read("defaults.yaml", data)
    profiles = _read("profiles.yaml", data)["profiles"]
    sets = _read("system_sets.yaml", data)
    settings = load_settings(data / "settings.json" if data is not None else None)
    apps = Apps(data / "apps" if data is not None else None, settings)
    _attach_models(profiles, (data if data is not None else data_dir()) / "models")
    check_system_sets(sets, "built-in system_sets.yaml", set(defaults["systems"]))
    validate_layer(defaults, "built-in defaults.yaml", user=False, system_ids=None, system_sets=sets, settings=settings, apps=apps)
    validate_layer(
        {"profiles": profiles},
        "built-in profiles.yaml",
        user=False,
        system_ids=set(defaults["systems"]),
        system_sets=sets,
        settings=settings,
        apps=apps,
    )
    return Builtin(defaults=defaults, profiles=profiles, settings=settings, apps=apps,
                   system_sets={name: spec["systems"] for name, spec in sets.items()})


def system_ids(builtin: Builtin) -> set[str]:
    return set(builtin.defaults["systems"])
