"""Which tiers apply to a device (docs/topics/configuration.md#matching-a-device)."""

from __future__ import annotations

from reap.device.facts import DeviceFacts


def chipset_family(soc_model: str, chipsets: dict) -> str | None:
    wanted = soc_model.strip().upper()
    if not wanted:
        return None
    for family, spec in chipsets.items():
        if wanted in {part.upper() for part in spec.get("soc_models", [])}:
            return family
    return None


def match_tier(match: dict) -> str:
    if "serial" in match:
        return "serial"
    if "model" in match:
        return "model"
    return "chipset"


def matches(match: dict, facts: DeviceFacts, family: str | None) -> bool:
    actual = {
        "chipset": family,
        "model": facts.model,
        "manufacturer": facts.manufacturer,
        "codename": facts.codename,
        "serial": facts.serial,
    }
    return all(actual.get(key) == str(value) for key, value in match.items())
