"""Which cores to install or update (docs/topics/retroarch.md#the-record)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Collection

from reap.buildbot.index import choose_build

CORE_CHANGES = ("install", "update")
CURRENT_BUILD_ONLY = "installs the buildbot's current build, not the recorded one (updates.cores is off)"
RETROARCH_REINSTALLED = "RetroArch was reinstalled (its firstInstallTime changed), so its cores are gone"


@dataclass(frozen=True)
class CorePlan:
    core: str
    build: str | None
    crc: str | None
    action: str
    reason: str = ""


def wanted_cores(values: dict) -> list[str]:
    return sorted({
        spec["core"]
        for spec in values["systems"].values()
        if spec.get("enabled") and spec.get("emulator") == "retroarch"
    })


def effective_record(state_data: dict, first_install_time: str | None) -> dict:
    """The core record, unless RetroArch is missing or was reinstalled (its cores went with its data).

    `first_install_time` is None when RetroArch isn't installed. An empty one (dumpsys printed no `firstInstallTime`)
    is compared like any other value, so the record still settles; a reinstall then goes unseen, as after clearing
    RetroArch's data (docs/topics/retroarch.md#the-record).
    """
    if first_install_time is None:
        return {}
    if (state_data.get("retroarch") or {}).get("first_install_time") != first_install_time:
        return {}
    return state_data.get("cores") or {}


def plan_cores(
    values: dict, crcs: dict[str, str], gles_major: int, record: dict, reinstall: bool, dropped: Collection[str] = ()
) -> list[CorePlan]:
    """`dropped`: the cores of a record that effective_record dropped because RetroArch was reinstalled."""
    plans = []
    for core in wanted_cores(values):
        chosen = choose_build(values["cores"][core]["builds"], crcs, gles_major)
        if chosen is None:
            plans.append(CorePlan(core, None, None, "failed", f"no Android build for GLES {gles_major} on the buildbot"))
            continue
        build, crc = chosen
        known = record.get(core)
        matches = known is not None and known.get("crc") == crc and known.get("build") == build
        reason = ""
        if known is None:
            action = "install"
            if core in dropped and not reinstall:  # with --reinstall-cores, the user asked for it anyway
                reason = RETROARCH_REINSTALLED
        elif reinstall:
            action = "install"
            if not matches and not values["updates"]["cores"]:  # the buildbot serves only its current build
                reason = CURRENT_BUILD_ONLY
        elif matches:
            action = "unchanged"
        elif values["updates"]["cores"]:
            action = "update"
        else:
            action, reason = "update available", "updates.cores is off"
        plans.append(CorePlan(core, build, crc, action, reason))
    return plans
