"""RetroArch's CoreSideloadActivity over adb (docs/topics/retroarch.md#procedure, #what-coresideloadactivity-does)."""

from __future__ import annotations

import time
from pathlib import Path

from reap.buildbot.index import SUFFIX
from reap.device.adb import DeviceLike
from reap.errors import DeviceError

ACTIVITY = "com.retroarch.browser.debug.CoreSideloadActivity"
STAGING = "/data/local/tmp/reap"
SUCCESS = "Running RetroArch with core"
START_POLLS = 16  # every 0.25 s: 4 s for the copy to start, which takes a fraction of a second
COPY_POLLS = 240  # 60 s for one that has started: the RP5 took over 4 s for fbneo (81 MB) and mame2003_plus (45 MB)
sleep = time.sleep


def first_launch(device: DeviceLike, package: str) -> None:
    """One launch so RetroArch's private cores folder exists; the sideload refuses without it."""
    device.shell(f"monkey -p {package} -c android.intent.category.LAUNCHER 1")
    sleep(3)
    device.shell(f"am force-stop {package}")


def _installed(log: str, name: str) -> bool:
    """The success line ends with the installed file, which keeps the staged name. The log is read from the
    start of a second, so it can hold the previous core's success line; that one names another file."""
    return any(SUCCESS in line and line.rstrip().endswith(f"/{name}") for line in log.splitlines())


def sideload(device: DeviceLike, package: str, local: Path, build_id: str) -> tuple[bool, str]:
    name = f"{build_id}{SUFFIX}"
    remote = f"{STAGING}/{name}"
    copying = f"Copying {remote} "
    device.shell(f"mkdir -p {STAGING}")
    try:
        try:
            device.push(Path(local), remote)
        except DeviceError as exc:
            return False, f"could not stage the core on the device: {exc}"
        since = device.shell("date +'%m-%d %H:%M:%S.000'").strip()
        try:
            started = device.shell(f"am start -n {package}/{ACTIVITY} --es LIBRETRO {remote}")
        except DeviceError as exc:  # a non-zero exit
            return False, f"the sideload activity refused to start: {exc}"
        errors = [line.strip() for line in started.splitlines() if line.startswith("Error")]
        if errors:
            return False, f"the sideload activity refused to start: {'; '.join(errors)}"
        log = ""
        for poll in range(COPY_POLLS):
            sleep(0.25)
            log = device.shell(f"logcat -d -T '{since}' -s sideload:D")
            if _installed(log, name):
                return True, "installed"
            if poll + 1 >= START_POLLS and copying not in log:
                break
    finally:
        device.shell(f"am force-stop {package}")
        device.shell(f"rm -f {remote}")
    if copying in log:
        return False, "the copy started but never finished; see `adb logcat -s sideload System.err`"
    return False, (
        "the sideload logged nothing: RetroArch could not find the staged file, "
        "or its cores folder does not exist yet (open RetroArch once and run again)"
    )
