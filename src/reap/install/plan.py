"""One outcome per app (docs/topics/install.md#outcomes, #signer-check)."""

from __future__ import annotations

import contextlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from reap.apk.inspect import ApkInfo
from reap.apk.signing import signer_digests, signers_match
from reap.device.adb import DeviceLike
from reap.device.facts import DeviceFacts
from reap.errors import ApkError, CacheError
from reap.install.wanted import Want
from reap.state import write_json_atomic

CHANGES = ("install", "upgrade")
SIGNER_MISMATCH = (
    "the installed copy is signed by someone else, probably from another source (Play Store or another fork). "
    "Android refuses to update it, and uninstalling first would delete the app's data, saves included. "
    "reap leaves it alone; uninstall it yourself if you want reap to manage it."
)

SignersOf = Callable[[str, int], tuple[str, ...]]


@dataclass(frozen=True)
class AppPlan:
    want: Want
    outcome: str
    package: str
    installed_code: int | None
    apk: ApkInfo | None
    apk_path: Path | None
    source_url: str | None
    reason: str = ""
    warning: str = ""


def decide(
    want: Want,
    apk: ApkInfo,
    apk_path: Path,
    source_url: str | None,
    installed: dict[str, int],
    facts: DeviceFacts,
    updates_on: bool,
    signers_of: SignersOf,
) -> AppPlan:
    current = installed.get(apk.package)

    def make(outcome: str, reason: str = "", warning: str = "") -> AppPlan:
        return AppPlan(want, outcome, apk.package, current, apk, apk_path, source_url, reason, warning)

    warning = ""
    if want.expected_package and apk.package != want.expected_package:
        if want.entry is not None and want.entry.allow_id_change:
            warning = f"the pack's APK is now {apk.package} (was {want.expected_package}); update the catalog"
        else:
            return make("blocked", f"the APK is {apk.package}, not {want.expected_package}; the pack entry now points at a different app")
    if apk.min_sdk > facts.sdk:
        return make("blocked", f"needs Android SDK {apk.min_sdk}; the device has {facts.sdk}")
    if apk.abis and not set(apk.abis) & set(facts.abis):
        return make("blocked", f"built for {', '.join(apk.abis)}; the device runs {', '.join(facts.abis)}")
    if current is None:
        return make("install", warning=warning)
    if apk.version_code > current:
        if want.hold:
            return make("update available", "held", warning)
        if not updates_on:
            return make("update available", "updates.apps is off", warning)
        if signers_match(signers_of(apk.package, current), apk.signers) is False:
            return make("blocked", SIGNER_MISMATCH, warning)
        return make("upgrade", warning=warning)
    if apk.version_code == current:
        return make("unchanged", warning=warning)
    return make("newer installed", warning=warning)


def _read_record(record: Path) -> tuple[str, ...] | None:
    """The signers a record holds. None when it is missing, can't be read or isn't a list of digests, so the
    caller pulls base.apk again and rewrites it."""
    try:
        digests = json.loads(record.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if isinstance(digests, list) and all(isinstance(d, str) for d in digests):
        return tuple(digests)
    return None


def _cache_error(package: str, exc: OSError) -> CacheError:
    """The signer cache folder can't be read or written: this app fails, not the run."""
    return CacheError(f"{package}: the signer cache can't be read or written ({exc})")


class InstalledSigners:
    """Signers of the installed copy: pull base.apk once per package and versionCode."""

    def __init__(self, device: DeviceLike, cache_dir: Path):
        self._device = device
        self._dir = Path(cache_dir)

    def __call__(self, package: str, version_code: int) -> tuple[str, ...]:
        record = self._dir / f"{package}-{version_code}.json"
        recorded = _read_record(record)
        if recorded is not None:
            return recorded
        lines = [l.strip()[len("package:"):] for l in self._device.shell(f"pm path {package}").splitlines() if l.strip().startswith("package:")]
        if not lines:
            return ()
        remote = next((l for l in lines if l.endswith("/base.apk")), lines[0])
        try:
            self._dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise _cache_error(package, exc) from exc
        local = self._dir / f"{package}-{version_code}.apk"
        try:
            self._device.pull(remote, local)  # a failed pull, such as a lost device, raises DeviceError
            digests = signer_digests(local)
        except OSError as exc:  # the pull reported success, so the device is there, but left no file that opens
            detail = exc.strerror or exc
            raise ApkError(f"{self._device.connection_id}: pull {remote} left no readable file ({detail})") from exc
        finally:
            with contextlib.suppress(OSError):  # what can't be opened often can't be deleted either
                local.unlink(missing_ok=True)
        try:
            write_json_atomic(record, list(digests), indent=None)
        except OSError as exc:
            raise _cache_error(package, exc) from exc
        return digests
