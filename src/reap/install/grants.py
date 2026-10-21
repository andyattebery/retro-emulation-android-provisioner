"""Grants reap gives the apps it installs (docs/topics/install.md#grants)."""

from __future__ import annotations

from dataclasses import dataclass

from reap.access import ALL_FILES, MANAGE_OP, READ, WRITE, op_allowed, predict
from reap.apk.inspect import ApkInfo
from reap.device.adb import DeviceLike
from reap.device.facts import package_info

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


def in_place(device: DeviceLike, grant: Grant) -> bool:
    """Whether the device shows the grant: `dumpsys package` lists the permission as granted, or `appops get` shows
    the app op as `allow`. `plan` asks before listing a grant, and `apply` again after making it."""
    if grant.kind == "permission":
        info = package_info(device, grant.package)
        return info is not None and grant.name in info.granted
    return op_allowed(device, grant.package, grant.name)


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
            if plan.outcome == "install" or not in_place(device, grant):
                grants.append(grant)
    return grants


def apply_grant(device: DeviceLike, grant: Grant) -> None:
    if grant.kind == "permission":
        device.shell(f"pm grant {grant.package} {grant.name}")
    else:
        device.shell(f"appops set {grant.package} {grant.name} allow")
