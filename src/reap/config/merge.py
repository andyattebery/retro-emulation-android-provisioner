"""Deep-merges config layers and remembers which layer set each value (docs/topics/configuration.md#merging)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SourcePath = tuple[str, ...]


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
        if isinstance(value, dict):
            if not isinstance(target.get(key), dict):
                _forget(sources, path)
                target[key] = {}
            if not value and not target[key]:
                sources[path] = label
            _merge(target[key], sources, value, path, label)
        else:
            _forget(sources, path)
            target[key] = list(value) if isinstance(value, list) else value
            sources[path] = label


def _forget(sources: dict, path: SourcePath) -> None:
    for existing in [p for p in sources if p[: len(path)] == path]:
        del sources[existing]
