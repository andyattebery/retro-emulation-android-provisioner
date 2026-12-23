"""Stand-ins for adb. Every later test drives reap through these, never through a real device."""

from __future__ import annotations

import shlex
from pathlib import Path
from typing import Callable

from reap.apk.inspect import inspect_apk
from reap.device.adb import AdbEntry, InstallResult, MissingFile


def device_props(**overrides: str) -> dict[str, str]:
    """getprop values for a plausible 8 Gen 2 handheld; override any key."""
    props = {
        "ro.serialno": "THOR0001",
        "ro.product.manufacturer": "AYN",
        "ro.product.model": "TestThor",
        "ro.product.device": "thor",
        "ro.soc.model": "SM8550",
        "ro.product.cpu.abilist": "arm64-v8a",
        "ro.build.version.sdk": "34",
        "ro.opengles.version": "196610",
    }
    props.update(overrides)
    return props


class FakeDevice:
    """A scripted device. A shell command with no handler fails the test, so nothing goes unnoticed, except
    `mkdir -p`, `cp` (no flags: it writes into the file that is there), an `rm -f` of a `.reap-tmp` copy, `ls -A1`
    (each file and folder in the folder, by name), the `find … stat` that lists each file under a folder with its size,
    `cmp -s <a> <b> || echo <n>` for each of some pairs, a `mv` of a file or folder onto a path that isn't there, and a
    `mv -n`, which moves nothing onto a file that is, also inside `if [ ! -e <path> ]; then …; fi`, which act on `remote_dirs` and `remote_files` as the device would,
    each alone or followed by `&& stat -c %s <file>` (its size) or `&& if [ -e <path> ]; then echo <word>; fi`, and
    `true`, which answers: the probe a step sends
    after a failed command, to tell a refused command from a lost device (a test that loses the device gives `true` a
    handler that raises). So a step that removes or replaces any other file, or moves one over another, fails every
    test unless the test lets it. `deleted` lists each copy `rm -f` removed."""

    def __init__(
        self,
        connection_id: str = "FAKE1",
        props: dict[str, str] | None = None,
        packages: dict[str, int] | None = None,
        dumpsys: dict[str, str] | None = None,
    ):
        self.connection_id = connection_id
        self.props = dict(props if props is not None else device_props())
        self.packages = dict(packages or {})
        self.dumpsys = dict(dumpsys or {})
        self.commands: list[str] = []
        self.pushed: dict[str, bytes] = {}
        self.pulled: list[tuple[str, Path]] = []
        self.installed: list[Path] = []
        self.install_outputs: dict[str, InstallResult] = {}
        self.remote_files: dict[str, bytes] = {}
        self.remote_dirs: set[str] = set()
        self.deleted: list[str] = []
        self.reads: list[str] = []
        self.streams: list[list] = []
        self._handlers: list[tuple[str, Callable[[str], str]]] = []

    def on(self, prefix: str, handler: Callable[[str], str]) -> None:
        self._handlers.append((prefix, handler))
        self._handlers.sort(key=lambda item: len(item[0]), reverse=True)

    def shell(self, command: str) -> str:
        self.commands.append(command)
        for prefix, handler in self._handlers:
            if command.startswith(prefix):
                return handler(command)
        if command == "true":
            return ""
        if command == "getprop":
            return "".join(f"[{key}]: [{value}]\n" for key, value in self.props.items())
        if command == "pm list packages --show-versioncode":
            return "".join(f"package:{p} versionCode:{v}\n" for p, v in self.packages.items())
        if command.startswith("dumpsys package "):
            package = command.split()[-1]
            return self.dumpsys.get(package, f"Unable to find package: {package}\n")
        if command.startswith(("mkdir -p ", "cp ", "rm -f ", "ls -A1 ", "mv ", "if [ ! -e ")):
            words, _, then = command.partition(" && ")
            said = [self._on_files(shlex.split(each)) for each in (words, then) if each]
            if None not in said:
                return "".join(said)
        if command.startswith("cmp -s "):
            words = shlex.split(command.replace("; cmp -s ", " ; cmp -s "))
            pairs = [words[at : at + 7] for at in range(0, len(words), 8)]
            if all(pair[:2] == ["cmp", "-s"] and pair[4:6] == ["||", "echo"] for pair in pairs):
                files = self.remote_files
                return "".join(f"{n}\n" for *_, a, b, _or, _echo, n in pairs if files[a] != files[b])
        if command.startswith("find "):
            words = shlex.split(command)
            if words[2:] == ["-type", "f", "-exec", "stat", "-c", "%s %n", "{}", "+"]:
                return "".join(f"{len(data)} {path}\n" for path, data in self.remote_files.items() if path.startswith(f"{words[1]}/"))
        raise AssertionError(f"FakeDevice: unexpected shell command {command!r}")

    def _on_files(self, words: list[str]) -> str | None:
        """What one command on files does and prints; None for a command this device doesn't know."""
        if words[0] == "mkdir" and len(words) == 3:
            self.remote_dirs.add(words[2])
            return ""
        if words[0] == "cp" and len(words) == 3 and not words[1].startswith("-"):
            self.remote_files[words[2]] = self.remote_files[words[1]]
            return ""
        if words[:3] == ["stat", "-c", "%s"] and len(words) == 4:
            return f"{len(self.remote_files[words[3]])}\n"
        if words[0] == "rm" and len(words) == 3 and words[2].endswith(".reap-tmp"):
            if self.remote_files.pop(words[2], None) is not None:
                self.deleted.append(words[2])
            return ""
        if words[0] == "ls" and len(words) == 3:
            inside = words[2].rstrip("/") + "/"
            paths = [*self.remote_files, *self.remote_dirs]
            names = {path[len(inside) :].split("/")[0] for path in paths if path.startswith(inside)}
            return "".join(f"{name}\n" for name in sorted(names))
        if words[:2] == ["mv", "-n"] and len(words) == 4:
            return "" if words[3] in self.remote_files else self._on_files(["mv", *words[2:]])
        if words[0] == "mv" and len(words) == 3 and not words[1].startswith("-") and self.exists(words[1]) \
                and not self.exists(words[2]):
            source, target = words[1:]
            for path in [path for path in self.remote_files if path == source or path.startswith(source + "/")]:
                self.remote_files[target + path[len(source) :]] = self.remote_files.pop(path)
            for path in [path for path in self.remote_dirs if path == source or path.startswith(source + "/")]:
                self.remote_dirs.discard(path)
                self.remote_dirs.add(target + path[len(source) :])
            return ""
        if words[:4] == ["if", "[", "!", "-e"] and words[5:7] == ["];", "then"] and words[-1] == "fi":
            return "" if self.exists(words[4]) else self._on_files([*words[7:-2], words[-2].removesuffix(";")])
        if words[:3] == ["if", "[", "-e"] and words[4:7] == ["];", "then", "echo"] and words[8:] == ["fi"]:
            return f"{words[7].removesuffix(';')}\n" if self.exists(words[3]) else ""
        return None

    def stream(self, command: str, seconds: int):
        """A scripted command's output line by line; `streams` records each call with how many of its lines the reader
        took before closing, so a test can see an early stop."""
        record = [command, 0, 0]
        self.streams.append(record)
        for prefix, handler in self._handlers:
            if command.startswith(prefix):
                text = handler(command)
                break
        else:
            raise AssertionError(f"FakeDevice: unexpected stream {command!r}")
        lines = text.splitlines()
        record[2] = len(lines)

        def gen():
            for line in lines:
                record[1] += 1
                yield line

        return gen()

    def push(self, local: Path, remote: str) -> None:
        self.pushed[remote] = self.remote_files[remote] = Path(local).read_bytes()

    def pull(self, remote: str, local: Path) -> None:
        self.pulled.append((remote, Path(local)))
        Path(local).write_bytes(self.remote_files[remote])

    def read(self, remote: str) -> bytes:
        self.reads.append(remote)
        if remote not in self.remote_files:
            raise MissingFile(f"{self.connection_id}: {remote} doesn't exist")
        return self.remote_files[remote]

    def exists(self, remote: str) -> bool:
        files = self.remote_files
        return remote in files or remote in self.remote_dirs or any(f.startswith(remote + "/") for f in files)

    def install(self, apk: Path) -> InstallResult:
        self.installed.append(Path(apk))
        return self.install_outputs.get(Path(apk).name, InstallResult(ok=True, output="Success"))


class FakeAdb:
    def __init__(
        self,
        devices: list[FakeDevice],
        states: dict[str, str] | None = None,
        version: str | None = "Android Debug Bridge version 1.0.41",
    ):
        self._devices = {d.connection_id: d for d in devices}
        self._states = dict(states or {})
        self._version = version

    def version(self) -> str | None:
        return self._version

    def devices(self) -> list[AdbEntry]:
        return [AdbEntry(tid, self._states.get(tid, "device"), "") for tid in self._devices]

    def device(self, connection_id: str) -> FakeDevice:
        return self._devices[connection_id]


# What InstallingDevice answers the settings step with, below any handler a test sets: no picker grants, no app ops,
# Android's settings key unset, and nothing from opening and closing an app.
_QUIET = {
    "dumpsys activity permissions": "",
    "appops get ": "No operations.\n",
    "settings get ": "null\n",
    "settings put ": "",
    "input keyevent ": "",
    "am force-stop ": "",
    "monkey -p ": "",
}


class InstallingDevice(FakeDevice):
    """A FakeDevice whose successful installs show up in `pm list packages` and `dumpsys package`, as on a real
    device. A new install, not an upgrade, gets a new `firstInstallTime`: 2026-10-12 11:00:<n>, for the device's
    n-th new install, and `userId=` 10000 + n, as Android numbers apps; its `targetSdk=` is the APK's. Grants take
    effect as on a device: `pm grant` adds the permission to the app's `dumpsys package` as granted, and `appops set`
    changes what `appops get` shows for that app and op. The settings step's other commands get the quiet answers in
    `_QUIET`. A handler a test sets comes before all of these.

    `fail_packages` maps a package to the failure code its install returns.
    """

    def __init__(self, *args, fail_packages: dict[str, str] | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fail_packages = dict(fail_packages or {})
        self.new_installs = 0
        self.ops: dict[tuple[str, str], str] = {}  # (package, op) -> the mode `appops set` gave it

    def shell(self, command: str) -> str:
        if any(command.startswith(prefix) for prefix, _handler in self._handlers):
            return super().shell(command)
        words = command.split()
        if command.startswith("pm grant ") and len(words) == 4:
            self.commands.append(command)
            line = f"      {words[3]}: granted=true, flags=[ ]\n"
            if line not in self.dumpsys.get(words[2], ""):
                self.dumpsys[words[2]] = self.dumpsys.get(words[2], "") + line
            return ""
        if command.startswith("appops set ") and len(words) == 5:
            self.commands.append(command)
            self.ops[(words[2], words[3])] = words[4]
            return ""
        if command.startswith("appops get ") and len(words) == 4 and (words[2], words[3]) in self.ops:
            self.commands.append(command)
            return f"{words[3]}: {self.ops[(words[2], words[3])]}\n"
        quiet = next((answer for prefix, answer in _QUIET.items() if command.startswith(prefix)), None)
        if quiet is None:
            return super().shell(command)
        self.commands.append(command)
        return quiet

    def install(self, apk: Path) -> InstallResult:
        info = inspect_apk(apk)
        if info.package in self.fail_packages:
            self.installed.append(Path(apk))
            return InstallResult(False, f"Failure [{self.fail_packages[info.package]}]")
        result = super().install(apk)
        if result.ok:
            if info.package not in self.packages:
                self.new_installs += 1
                self.dumpsys[info.package] = (
                    f"    userId={10000 + self.new_installs}\n"
                    f"    versionCode={info.version_code} minSdk={info.min_sdk} targetSdk={info.target_sdk}\n"
                    f"    versionName={info.version_name}\n    firstInstallTime=2026-10-12 11:00:{self.new_installs:02d}\n"
                )
            self.packages[info.package] = info.version_code
        return result
