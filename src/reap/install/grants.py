"""Grants reap gives the apps it installs (docs/topics/install.md#grants)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from reap.access import ALL_FILES, MANAGE_OP, READ, WRITE, predict
from reap.apk.inspect import ApkInfo
from reap.device.adb import DeviceLike

# A grant is (kind, name). A "permission" is a runtime permission, given with `pm grant`; an "appop" is set with
# `appops set`. App key -> the grants that don't follow from its APK's storage model.
BY_KEY: dict[str, tuple[tuple[str, str], ...]] = {
    "obtainium": (("appop", "REQUEST_INSTALL_PACKAGES"),),
}


@dataclass(frozen=True)
class Grant:
    package: str
    kind: str
    name: str


def _in_place(device: DeviceLike, grant: Grant) -> bool:
    if grant.kind == "permission":
        state = device.shell(f"dumpsys package {grant.package}")
        return re.search(rf"\b{re.escape(grant.name)}: granted=true\b", state) is not None
    state = device.shell(f"appops get {grant.package} {grant.name}")
    return re.search(rf"\b{grant.name}: allow\b", state) is not None


def storage_grants(apk: ApkInfo, device_sdk: int) -> tuple[tuple[str, str], ...]:
    """The grants the app's storage model runs on, on this device (docs/topics/install.md#storage-access): the
    all-files app op, or a legacy app's two storage permissions when it asks for both here. A scoped app gets none."""
    access = predict(apk, device_sdk, (READ, WRITE, MANAGE_OP))
    if access.model == ALL_FILES:
        return (("appop", MANAGE_OP),)
    if access.granted:  # legacy, with both permissions asked for on this device
        return (("permission", READ), ("permission", WRITE))
    return ()


def needed_grants(device: DeviceLike, plans, device_sdk: int) -> list[Grant]:
    grants = []
    for plan in plans:
        if plan.outcome == "blocked":
            continue
        wanted = BY_KEY.get(plan.want.key, ())
        if plan.apk is not None:
            wanted = storage_grants(plan.apk, device_sdk) + wanted
        for kind, name in wanted:
            grant = Grant(plan.package, kind, name)
            if plan.outcome == "install" or not _in_place(device, grant):
                grants.append(grant)
    return grants


def apply_grant(device: DeviceLike, grant: Grant) -> None:
    if grant.kind == "permission":
        device.shell(f"pm grant {grant.package} {grant.name}")
    else:
        device.shell(f"appops set {grant.package} {grant.name} allow")
