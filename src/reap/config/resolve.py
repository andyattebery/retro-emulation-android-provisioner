"""Builds one device's config from the seven tiers (docs/topics/configuration.md#the-waterfall) and the system set they
pick (docs/topics/configuration.md#system-sets)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from reap.config.builtin import Builtin
from reap.config.match import chipset_family, match_tier, matches
from reap.config.merge import Layer, merge_layers
from reap.config.options import settle
from reap.config.validate import NO_SET, check_chipsets, validate_resolved
from reap.device.facts import DeviceFacts
from reap.errors import ConfigError

_TIERS = {
    ("built-in", "chipset"): 2,
    ("built-in", "model"): 3,
    ("user", "chipset"): 5,
    ("user", "model"): 6,
    ("user", "serial"): 7,
}


_YOURS = 4  # the lowest tier of yours: config.yaml's top level


@dataclass(frozen=True)
class Resolved:
    """One device's config: its merged `values`, the layer that set each (`sources`, by path), and the paths of those that
    one of your own tiers set (`yours`). `on_card` is what you wrote for each folder that `card:` put on the device's SD card, by path
    (reap.config.card.put_on_card): `values` has where that is."""

    values: dict[str, Any]
    sources: dict[tuple[str, ...], str]
    family: str | None
    layers: tuple[str, ...]
    yours: frozenset[tuple[str, ...]] = frozenset()
    on_card: dict[tuple[str, ...], str] = field(default_factory=dict)


def merged_chipsets(builtin: Builtin, user: dict) -> dict:
    """The chipsets table from tiers 1 and 4 only, so no profile can change its own match."""
    chipsets = merge_layers(
        [
            Layer(1, "built-in defaults", {"chipsets": builtin.defaults.get("chipsets", {})}),
            Layer(4, "config.yaml top level", {"chipsets": user.get("chipsets", {})}),
        ]
    ).values.get("chipsets", {})
    check_chipsets(chipsets)
    return chipsets


def _overrides(entry: dict) -> dict:
    return {key: value for key, value in entry.items() if key not in ("name", "match")}


def _set_layer(builtin: Builtin, layers: list[Layer]) -> list[Layer]:
    """The picked system set, as the layer that turns its systems on; no layer for `none`. The highest tier that has a
    `system_set` picks it."""
    picked = next((layer.data["system_set"] for layer in reversed(layers) if "system_set" in layer.data), NO_SET)
    if picked == NO_SET:
        return []
    if picked not in builtin.system_sets:
        raise ConfigError(f"system_set: the built-in data has no set named {picked}")
    systems = {system: {"enabled": True} for system in builtin.system_sets[picked]}
    return [Layer(3, f'system set "{picked}"', {"systems": systems})]


def resolve(builtin: Builtin, user: dict, facts: DeviceFacts) -> Resolved:
    family = chipset_family(facts.soc_model, merged_chipsets(builtin, user))
    layers = [Layer(1, "built-in defaults", builtin.defaults)]

    profiles = [p for p in builtin.profiles if matches(p["match"], facts, family)]
    models = [p for p in profiles if match_tier(p["match"]) == "model"]
    if len(models) > 1:
        names = ", ".join(p["name"] for p in models)
        raise ConfigError(f"{facts.serial}: built-in model profiles {names} all match; the built-in data is wrong")
    for tier in ("chipset", "model"):
        for profile in (p for p in profiles if match_tier(p["match"]) == tier):
            label = f'built-in {tier} profile "{profile["name"]}"'
            layers.append(Layer(_TIERS[("built-in", tier)], label, _overrides(profile)))

    user_layers = [Layer(4, "config.yaml top level", {k: v for k, v in user.items() if k != "profiles"})]

    yours = [p for p in user.get("profiles", []) if matches(p["match"], facts, family)]
    for tier in ("chipset", "model", "serial"):
        for profile in (p for p in yours if match_tier(p["match"]) == tier):
            label = f'config.yaml profile "{profile["name"]}" ({tier})'
            user_layers.append(Layer(_TIERS[("user", tier)], label, _overrides(profile)))

    # the set sits above the built-in tiers and below yours, whichever tier picked it: any line of yours beats it
    layers += _set_layer(builtin, layers + user_layers) + user_layers

    merged = merge_layers(layers)
    for key, spec in merged.values.get("cores", {}).items():
        if "builds" not in spec:  # the documented default (configuration.md key reference)
            spec["builds"] = [{"id": key}]
            merged.sources.pop(("cores", key), None)
            merged.sources[("cores", key, "builds")] = "built-in defaults"
    # a list that adds up names each layer that gave it something, the highest last
    labels = tuple(layer.label for layer in layers if layer.tier >= _YOURS)
    yours = frozenset(path for path, label in merged.sources.items() if label.endswith(labels))
    # a look one of your tiers touches is checked against the shader facts; the built-in ones are a test's to check
    touched = {path[1] for path in yours if path[0] == "shaders" and len(path) > 1}
    validate_resolved(
        merged.values, f"config for {facts.serial}", settings=builtin.settings, pack=builtin.apps.shader_pack, names=touched,
        stored=builtin.apps,
    )
    settle(merged.values, builtin.apps)
    return Resolved(merged.values, merged.sources, family, tuple(layer.label for layer in layers), yours)
