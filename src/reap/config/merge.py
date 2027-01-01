"""Deep-merges config layers and remembers which layer set each value (docs/topics/configuration.md#merging)."""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any

SourcePath = tuple[str, ...]

# Maps a higher tier replaces whole, never key by key. A profile's controller and screen facts are complete in every
# tier (validation checks each block), so a key-by-key merge of two of them could be an invalid mix, such as
# `switch: null` beside two arrangements.
ATOMIC: frozenset[SourcePath] = frozenset({("controller",), ("screen",)})


def _afresh(path: SourcePath, held: dict, value: dict) -> bool:
    """What a tier starts afresh, dropping what the tiers below gave (docs/topics/configuration.md#merging): a look it gives its
    presets, since their parameters are another preset's, and a theme where it names another than they did, since their choices
    are that theme's."""
    if len(path) == 2 and path[0] == "shaders":
        return "presets" in value
    if len(path) == 3 and path[0] == "apps" and path[2] == "theme" and "name" in held and "name" in value:
        return str(held["name"]).casefold() != str(value["name"]).casefold()
    return False


def _adds(path: SourcePath) -> bool:
    """The one list that adds up instead of being replaced: a chipset family's part numbers. A family with its built-in
    numbers dropped would leave their devices in none (docs/topics/configuration.md#merging)."""
    return len(path) == 3 and path[0] == "chipsets" and path[2] == "soc_models"


@dataclass(frozen=True)
class Layer:
    tier: int
    label: str
    data: dict[str, Any]


@dataclass
class Merged:
    values: dict[str, Any] = field(default_factory=dict)
    sources: dict[SourcePath, str] = field(default_factory=dict)


def merge_layers(layers: list[Layer]) -> Merged:
    merged = Merged()
    for layer in layers:
        _merge(merged.values, merged.sources, layer.data, (), layer.label)
    return merged


def _merge(target: dict, sources: dict, data: dict, prefix: SourcePath, label: str) -> None:
    for key, value in data.items():
        path = prefix + (key,)
        if isinstance(value, dict) and path not in ATOMIC:
            if not isinstance(target.get(key), dict) or _afresh(path, target[key], value):
                _forget(sources, path)
                target[key] = {}
            if not value and not target[key]:
                sources[path] = label
            _merge(target[key], sources, value, path, label)
        elif _adds(path) and key in target:
            have = {part.upper() for part in target[key]}
            if new := [part for part in value if part.upper() not in have]:
                target[key] = target[key] + new
                sources[path] = f"{sources[path]} + {label}"
        else:
            _forget(sources, path)
            target[key] = copy.deepcopy(value) if path in ATOMIC else list(value) if isinstance(value, list) else value
            sources[path] = label


def _forget(sources: dict, path: SourcePath) -> None:
    for existing in [p for p in sources if p[: len(path)] == path]:
        del sources[existing]
