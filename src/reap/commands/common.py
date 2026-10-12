"""Shared by commands: loading both configs and choosing devices (docs/topics/cli.md#choosing-a-device)."""

from __future__ import annotations

import argparse
from dataclasses import dataclass

from reap.config.builtin import Builtin, load_builtin, system_ids
from reap.config.match import chipset_family, match_tier, matches
from reap.config.resolve import merged_chipsets
from reap.config.user import load_user
from reap.context import Context
from reap.device.adb import AdbEntry, DeviceLike
from reap.device.facts import DeviceFacts, read_facts
from reap.errors import DeviceError

STATE_HINTS = {
    "unauthorized": "accept the USB debugging prompt on the device",
    "offline": "reconnect the device, or restart adb with `adb kill-server`",
    "no permissions": "on Linux, add a udev rule for the device",
}


@dataclass(frozen=True)
class Connected:
    """A connected device that is ready to use, and what reap read from it."""

    device: DeviceLike
    facts: DeviceFacts


def load_configs(ctx: Context) -> tuple[Builtin, dict]:
    builtin = load_builtin()
    return builtin, load_user(ctx.workspace.config_path, system_ids(builtin))


def connected(ctx: Context) -> tuple[list[Connected], list[AdbEntry]]:
    ready: list[Connected] = []
    unusable: list[AdbEntry] = []
    for entry in ctx.adb.devices():
        if entry.state == "device":
            device = ctx.adb.device(entry.connection_id)
            ready.append(Connected(device, read_facts(device)))
        else:
            unusable.append(entry)
    return ready, unusable


def add_device_options(parser: argparse.ArgumentParser, allow_all: bool) -> None:
    parser.add_argument("-d", "--device", help="serial, ADB connection id, or the name of a profile that matches by serial")
    if allow_all:
        parser.add_argument("--all", action="store_true", help="every connected device, one after another")


def _by_profile_name(builtin: Builtin, user: dict, ready: list[Connected], name: str) -> list[Connected]:
    """`-d <name>`: the connected device that one of the user's serial profiles matches."""
    profile = next((p for p in user.get("profiles", []) if p.get("name") == name), None)
    if profile is None:
        return []
    tier = match_tier(profile["match"])
    if tier != "serial":
        raise DeviceError(
            f"profile `{name}` matches by {tier}, so it can cover several devices; "
            "give -d a serial, or the name of a profile that matches by serial"
        )
    chipsets = merged_chipsets(builtin, user)
    return [c for c in ready if matches(profile["match"], c.facts, chipset_family(c.facts.soc_model, chipsets))]


def select(ctx: Context, builtin: Builtin, user: dict, device_arg: str | None, all_devices: bool) -> list[Connected]:
    ready, unusable = connected(ctx)
    if not ready:
        why = "; ".join(f"{e.connection_id} is {e.state}" for e in unusable)
        raise DeviceError("no usable device connected" + (f" ({why})" if why else ""))
    if all_devices:
        return ready
    if device_arg:
        hits = [c for c in ready if device_arg in (c.facts.serial, c.facts.connection_id)]
        if not hits:
            hits = _by_profile_name(builtin, user, ready, device_arg)
        if len(hits) == 1:
            return hits
        if not hits:
            raise DeviceError(f"no connected device matches `{device_arg}`")
        serials = ", ".join(c.facts.serial for c in hits)
        raise DeviceError(f"`{device_arg}` matches {len(hits)} connected devices; use a serial: {serials}")
    if len(ready) == 1:
        return ready
    serials = ", ".join(c.facts.serial for c in ready)
    raise DeviceError(f"several devices are connected; pick one with -d or use --all: {serials}")
