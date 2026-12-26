"""Shared by commands: loading both configs and choosing devices (docs/topics/cli.md#choosing-a-device)."""

from __future__ import annotations

import argparse
from collections import Counter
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
    "authorizing": "wait a moment, then try again",
    "connecting": "wait a moment, then try again",
}
UNREADABLE = "unreadable"  # adb lists the device, but reap couldn't read its properties


def why_unusable(entry: AdbEntry) -> str:
    """What to do about a connected device reap can't use."""
    if entry.state == UNREADABLE:
        return entry.description
    return STATE_HINTS.get(entry.state, "not usable")


@dataclass(frozen=True)
class Connected:
    """A connected device that is ready to use, and what reap read from it."""

    device: DeviceLike
    facts: DeviceFacts


def load_configs(ctx: Context) -> tuple[Builtin, dict]:
    builtin = load_builtin()
    user = load_user(ctx.workspace.config_path, system_ids(builtin), system_sets=builtin.system_sets,
                     settings=builtin.settings, apps=builtin.apps)
    return builtin, user


def connected(ctx: Context) -> tuple[list[Connected], list[AdbEntry]]:
    """Every device adb lists: the ones reap can use, and the ones it can't."""
    ready: list[Connected] = []
    unusable: list[AdbEntry] = []
    for entry in ctx.adb.devices():
        if entry.state != "device":
            unusable.append(entry)
            continue
        device = ctx.adb.device(entry.connection_id)
        try:
            ready.append(Connected(device, read_facts(device)))
        except DeviceError as exc:
            reason = str(exc).removeprefix(f"{entry.connection_id}: ")
            unusable.append(AdbEntry(entry.connection_id, UNREADABLE, reason))
    return ready, unusable


def add_device_options(parser: argparse.ArgumentParser, allow_all: bool) -> None:
    parser.add_argument("-d", "--device", help="serial, ADB connection id, or the name of a profile that matches by serial")
    if allow_all:
        parser.add_argument("--all", action="store_true", help="every connected device, one after another")


def add_library_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--no-library", action="store_true", help="leave your library out: don't ask your copy tool what is left to copy")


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


def _listing(ready: list[Connected], unusable: list[AdbEntry]) -> str:
    """Every connected device, for an error that asks you to choose. A shared serial gets its connection id."""
    counts = Counter(c.facts.serial for c in ready)
    usable = [
        c.facts.serial if counts[c.facts.serial] == 1 else f"{c.facts.serial} ({c.facts.connection_id})"
        for c in ready
    ]
    stuck = [f"{e.connection_id} is {e.state}: {why_unusable(e)}" for e in unusable]
    return "; ".join(([", ".join(usable)] if usable else []) + stuck)


def _named(builtin: Builtin, user: dict, ready: list[Connected], unusable: list[AdbEntry], device_arg: str) -> Connected:
    hits = [c for c in ready if device_arg in (c.facts.serial, c.facts.connection_id)]
    if not hits:
        stuck = [e for e in unusable if e.connection_id == device_arg]
        if stuck:
            raise DeviceError(f"`{device_arg}` can't be used: {_listing([], stuck)}")
        hits = _by_profile_name(builtin, user, ready, device_arg)
    if len(hits) == 1:
        return hits[0]
    if not hits:
        raise DeviceError(f"no connected device matches `{device_arg}`")
    ids = ", ".join(c.facts.connection_id for c in hits)
    raise DeviceError(f"`{device_arg}` matches {len(hits)} connected devices; use a connection id: {ids}")


def select(
    ctx: Context,
    builtin: Builtin,
    user: dict,
    device_arg: str | None,
    all_devices: bool,
    *,
    offer_all: bool = False,
) -> list[Connected]:
    """The devices a command works on. It never skips a connected device or guesses between several.

    `offer_all` says the command has `--all`, so the advice may suggest it.
    """
    ready, unusable = connected(ctx)
    if not ready and not unusable:
        raise DeviceError("no device connected")
    if device_arg:
        return [_named(builtin, user, ready, unusable, device_arg)]
    if not ready:
        raise DeviceError(f"no usable device connected ({_listing([], unusable)})")
    if all_devices:
        if unusable:
            raise DeviceError(f"--all needs every connected device to be usable: {_listing([], unusable)}")
        return ready
    if len(ready) == 1 and not unusable:
        return ready
    advice = "pick one with -d or use --all" if offer_all else "pick one with -d"
    raise DeviceError(f"several devices are connected; {advice}: {_listing(ready, unusable)}")
