"""Grants reap gives the apps it installs (docs/topics/install.md#grants)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from reap.device.adb import DeviceLike

# App key -> its grants. A "permission" is a runtime permission, given with `pm grant`: RetroArch's
# buildbot build targets SDK 28 and uses legacy storage, which runs on the two storage permissions
# (docs/topics/install.md#storage-access). An "appop" is set with `appops set`.
GRANTS: dict[str, tuple[tuple[str, str], ...]] = {
    "retroarch": (
        ("permission", "android.permission.READ_EXTERNAL_STORAGE"),
        ("permission", "android.permission.WRITE_EXTERNAL_STORAGE"),
    ),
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


def needed_grants(device: DeviceLike, plans) -> list[Grant]:
    grants = []
    for plan in plans:
        if plan.outcome == "blocked":
            continue
        for kind, name in GRANTS.get(plan.want.key, ()):
            grant = Grant(plan.package, kind, name)
            if plan.outcome == "install" or not _in_place(device, grant):
                grants.append(grant)
    return grants


def apply_grant(device: DeviceLike, grant: Grant) -> None:
    if grant.kind == "permission":
        device.shell(f"pm grant {grant.package} {grant.name}")
    else:
        device.shell(f"appops set {grant.package} {grant.name} allow")
