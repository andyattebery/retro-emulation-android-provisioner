"""A FakeDevice that answers RetroArch's sideload commands the way docs/topics/retroarch.md describes."""

from __future__ import annotations

from tests.fakes import InstallingDevice, device_props

PACKAGE = "com.retroarch.aarch64"


def retroarch_device(installed: bool = True, sideload_works: bool = True, first_install_time: str = "2026-10-12 11:00:00"):
    dev = InstallingDevice(props=device_props(), packages={PACKAGE: 1597175272} if installed else {})
    dev.sideload_works = sideload_works
    dev.log = []  # the `sideload` tag's lines; the clock never moves, so every read returns all of them
    dev.granted = set()

    def dumpsys(command):
        if PACKAGE not in dev.packages:
            return f"Unable to find package: {PACKAGE}\n"
        granted = "".join(f"      {name}: granted=true, flags=[ ]\n" for name in sorted(dev.granted))
        return f"    versionName=1.22.2\n    primaryCpuAbi=arm64-v8a\n    firstInstallTime={first_install_time}\n{granted}"

    def grant(command):
        dev.granted.add(command.split()[-1])
        return ""

    def start(command):
        if dev.sideload_works:
            staged = command.split("--es LIBRETRO ")[1].strip()
            name = staged.rsplit("/", 1)[1]
            dev.log += [f"10-12 17:00:00.100 D sideload: Copying {staged} to /data/user/0/{PACKAGE}/cores/{name}",
                        f"10-12 17:00:00.200 D sideload: Running RetroArch with core /data/user/0/{PACKAGE}/cores/{name}"]
        return "Starting: Intent { cmp=... }\n"

    def logcat(command):
        return "".join(line + "\n" for line in dev.log)

    dev.on(f"dumpsys package {PACKAGE}", dumpsys)
    dev.on("pm grant", grant)
    dev.on("am start -n", start)
    dev.on("logcat -d -T", logcat)
    for prefix in ("monkey -p", "am force-stop", "mkdir -p", "rm -f"):
        dev.on(prefix, lambda command: "")
    dev.on("date", lambda command: "10-12 17:00:00.000\n")
    return dev
