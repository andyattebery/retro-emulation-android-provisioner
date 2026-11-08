"""What an app can reach by path on each volume of a device: its storage model, predicted from its APK and the planned
grants, or read from the device (docs/topics/install.md#storage-access, docs/topics/install.md#by-volume)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Collection

from reap.apk.inspect import ApkInfo
from reap.device.adb import DeviceLike
from reap.device.facts import package_info

LEGACY, ALL_FILES, SCOPED = "legacy", "all_files", "scoped"
READ = "android.permission.READ_EXTERNAL_STORAGE"
WRITE = "android.permission.WRITE_EXTERNAL_STORAGE"
MANAGE = "android.permission.MANAGE_EXTERNAL_STORAGE"
MANAGE_OP = "MANAGE_EXTERNAL_STORAGE"  # the app op that grants all-files access
LEGACY_OP = "LEGACY_STORAGE"  # the app op that shows Android gave the app legacy storage

# A granted model's reach by path, per volume: (read, write). Anything else reaches only its own folders, which the
# places code handles by their base, not here.
_BY_VOLUME = {
    LEGACY: {"primary": (True, True), "removable": (True, False)},
    ALL_FILES: {"primary": (True, True), "removable": (True, True)},
}


@dataclass(frozen=True)
class Access:
    """An app's storage model; whether what the model runs on is granted; and whether this is predicted (from its APK
    and the planned grants) rather than read from the device."""

    model: str
    granted: bool
    predicted: bool

    def _reach(self, volume: str) -> tuple[bool, bool]:
        return _BY_VOLUME.get(self.model, {}).get(volume, (False, False)) if self.granted else (False, False)

    def can_read(self, volume: str) -> bool:
        return self._reach(volume)[0]

    def can_write(self, volume: str) -> bool:
        return self._reach(volume)[1]


def storage_model(target_sdk: int, legacy_flag: bool, requests_manage: bool, device_sdk: int) -> str:
    """Android's rules. On SDK 28 and lower there is no scoped storage: every app has legacy storage. All-files access
    exists from SDK 30 on, for an app that asks for it. Otherwise an app has legacy storage when it targets SDK 28 or
    lower, or 29 with the legacy flag (Android ignores the flag from target 30 on), and scoped storage when not."""
    if device_sdk <= 28:
        return LEGACY
    if requests_manage and device_sdk >= 30:
        return ALL_FILES
    if target_sdk <= 28 or (target_sdk == 29 and legacy_flag):
        return LEGACY
    return SCOPED


def _requests(apk: ApkInfo, name: str, device_sdk: int) -> bool:
    """The APK asks for the permission on this device: a `maxSdkVersion` below the device's SDK drops it."""
    return any(p.name == name and (p.max_sdk is None or p.max_sdk >= device_sdk) for p in apk.permissions)


def predict(apk: ApkInfo, device_sdk: int, planned: Collection[str]) -> Access:
    """The app's access once the `planned` grants (permission names and app ops) are in place. A legacy app needs both
    storage permissions, and one capped below this device can't be granted."""
    model = storage_model(apk.target_sdk, apk.legacy_storage, _requests(apk, MANAGE, device_sdk), device_sdk)
    if model == LEGACY:
        both = _requests(apk, READ, device_sdk) and _requests(apk, WRITE, device_sdk)
        granted = both and READ in planned and WRITE in planned
    else:
        granted = model == ALL_FILES and MANAGE_OP in planned
    return Access(model, granted, predicted=True)


def op_allowed(dev: DeviceLike, package: str, op: str) -> bool:
    """`appops get` shows the app op as `allow` for the package."""
    return re.search(rf"\b{re.escape(op)}: allow\b", dev.shell(f"appops get {package} {op}")) is not None


def read(dev: DeviceLike, package: str, device_sdk: int) -> Access | None:
    """The app's access as the device has decided it; None when the app isn't installed. Android has already dropped
    any permission capped below this device, and the LEGACY_STORAGE app op shows whether legacy storage applies."""
    info = package_info(dev, package)
    if info is None:
        return None
    # A real device's dumpsys always shows the target SDK. Without it, the app counts as targeting the device's own
    # SDK: reap's choice, not Android's rule, so that it claims no path access the device doesn't show.
    target = info.target_sdk if info.target_sdk is not None else device_sdk
    model = storage_model(target, False, MANAGE in info.requested, device_sdk)
    if model == SCOPED and op_allowed(dev, package, LEGACY_OP):
        model = LEGACY  # Android gave the app legacy storage, whatever its target SDK says
    if model == LEGACY:
        granted = {READ, WRITE} <= info.granted
    else:
        granted = model == ALL_FILES and op_allowed(dev, package, MANAGE_OP)
    return Access(model, granted, predicted=False)
