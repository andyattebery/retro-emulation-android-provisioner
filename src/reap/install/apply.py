"""Carries out install and upgrade outcomes (docs/topics/install.md#order-of-an-apply, #errors)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from reap.device.adb import DeviceLike
from reap.errors import DeviceError
from reap.install.plan import CHANGES, AppPlan
from reap.state import DeviceState

DONE = {"install": "installed", "upgrade": "upgraded"}
ERROR_HINTS = {
    "INSTALL_FAILED_UPDATE_INCOMPATIBLE": "signed by someone else; reap never uninstalls to get past this",
    "INSTALL_FAILED_OLDER_SDK": "the app needs a newer Android than this device has",
    "INSTALL_FAILED_NO_MATCHING_ABIS": "the app has no build for this device's CPU",
    "INSTALL_FAILED_DEPRECATED_SDK_VERSION": "the app targets an Android version this device rejects; reap never bypasses this",
    "INSTALL_FAILED_VERSION_DOWNGRADE": "reap tried to downgrade, which is a reap bug; please report it",
    "INSTALL_FAILED_INSUFFICIENT_STORAGE": "the device is out of storage",
}
PARSE_HINT = "the downloaded file is damaged; it was removed from the cache and is downloaded again next run"
NOT_ATTEMPTED = "not attempted: the device was lost"


@dataclass(frozen=True)
class AppResult:
    plan: AppPlan
    ok: bool
    message: str


def apply_apps(device: DeviceLike, plans: Iterable[AppPlan], state: DeviceState, cache) -> list[AppResult]:
    """One result per app with a change. A lost device ends the loop instead of raising, so what was
    done is still reported; the pipeline's next adb call then stops the device (install.md#order-of-an-apply)."""
    changes = [plan for plan in plans if plan.outcome in CHANGES]
    results = []
    for index, plan in enumerate(changes):
        try:
            results.append(_apply_one(device, plan, state, cache))
        except DeviceError as exc:
            results.append(AppResult(plan, False, str(exc)))
            results += [AppResult(rest, False, NOT_ATTEMPTED) for rest in changes[index + 1 :]]
            break
    return results


def _apply_one(device: DeviceLike, plan: AppPlan, state: DeviceState, cache) -> AppResult:
    outcome = device.install(plan.apk_path)
    if outcome.ok:
        apk = plan.apk
        state.record_app(plan.package, plan.want.key, apk.version_code, apk.version_name, apk.sha256, plan.source_url)
        state.save()
        return AppResult(plan, True, f"{DONE[plan.outcome]} {apk.version_name}")
    code = outcome.failure_code
    if code is None:
        # `adb install` exits non-zero with no code when the device itself is gone. Then this raises
        # DeviceError; if the device answers, the failure is this app's own.
        device.shell("true")
    if code and code.startswith("INSTALL_PARSE_FAILED") and plan.source_url:
        try:
            cache.forget(plan.source_url)
            hint = PARSE_HINT
        except OSError as exc:  # the app has failed already; this must not stop the apps after it
            hint = (
                f"the downloaded file is damaged, and reap could not remove it from the cache ({exc.strerror or exc}); "
                f"delete {plan.apk_path} so the next run downloads it again"
            )
    else:
        hint = ERROR_HINTS.get(code or "", outcome.output)
    return AppResult(plan, False, f"{code or 'install failed'}: {hint}")
