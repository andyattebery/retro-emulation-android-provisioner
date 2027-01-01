"""Stand-ins for adb. Every later test drives reap through these, never through a real device."""

from __future__ import annotations

import re
import shlex
from pathlib import Path
from typing import Callable

from reap.apk.inspect import inspect_apk
from reap.device.adb import AdbEntry, InstallResult, MissingFile


def device_props(**overrides: str) -> dict[str, str]:
    """getprop values for a plausible handheld; override any key. Its chip is in no family, so no built-in chipset profile
    turns systems on in a test that names its own."""
    props = {
        "ro.serialno": "THOR0001",
        "ro.product.manufacturer": "AYN",
        "ro.product.model": "TestThor",
        "ro.product.device": "thor",
        "ro.soc.model": "SM0000",
        "ro.product.cpu.abilist": "arm64-v8a",
        "ro.build.version.sdk": "34",
        "ro.opengles.version": "196610",
    }
    props.update(overrides)
    return props


def with_card(device, volumes: str = "public:179,1 mounted 1234-ABCD\n"):
    """The device, with these removable volumes as `sm list-volumes public` prints them, each mounted one's folder there."""
    device.on("sm list-volumes public", lambda command: volumes)
    device.remote_dirs |= {f"/storage/{line.split()[-1]}" for line in volumes.splitlines() if " mounted" in line}
    return device


class FakeDevice:
    """A scripted device, its files in `remote_files` and `remote_dirs`. It answers a command a test gave a handler (`on`), and:

    - `getprop`, `pm list packages` and `dumpsys package`, from `props`, `packages` and `dumpsys`;
    - `mkdir -p`; `cp` with no flags; `mv`, onto a path that isn't there; `mv -n`; and `rm -f` and `rm -rf`, of a `.reap-tmp` copy only,
      each file listed in `deleted`;
    - `df -k`, with `free` bytes free on whatever storage;
    - `ls -A1`; `find <folder> -type f`, with each file's size; `stat -c %s`; and `cmp -s`, for some pairs;
    - `if [ -e … ]` with an `echo`, and `if [ ! -e … ]` with one of the commands above;
    - `if cd <folder> …`, Obtainium's app list: the `.json` files in it, or that there is no such folder;
    - `true`, which a step sends to tell a refused command from a lost device: a test that loses it has `true` raise.

    Any other command fails the test, and so does removing another file or moving one over another: nothing goes unnoticed.

    With `shared_storage`, a path is found by any of its names, as in Android's shared storage: in any case, each file and
    folder keeping the one it was made with, under `/sdcard`, and with a slash too many."""

    def __init__(
        self,
        connection_id: str = "FAKE1",
        props: dict[str, str] | None = None,
        packages: dict[str, int] | None = None,
        dumpsys: dict[str, str] | None = None,
        shared_storage: bool = False,
    ):
        self.connection_id = connection_id
        self.shared_storage = shared_storage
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
        self.free = 64 * 10**9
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
        if command.startswith(("mkdir -p ", "cp ", "rm -f ", "rm -rf ", "ls -A1 ", "mv ", "if [ ! -e ")):
            words, _, then = command.partition(" && ")
            said = [self._on_files(shlex.split(each)) for each in (words, then) if each]
            if None not in said:
                return "".join(said)
        if command.startswith("cmp -s "):
            words = shlex.split(command.replace("; cmp -s ", " ; cmp -s "))
            pairs = [words[at : at + 7] for at in range(0, len(words), 8)]
            if all(pair[:2] == ["cmp", "-s"] and pair[4:6] == ["||", "echo"] for pair in pairs):
                files = self.remote_files
                return "".join(f"{n}\n" for *_, a, b, _or, _echo, n in pairs if files[self._real(a)] != files[self._real(b)])
        if command.startswith("if cd "):
            folder = shlex.split(command)[2]
            files = [data.decode() for path, data in sorted(self.remote_files.items())
                     if path.rpartition("/")[0] == folder and path.endswith(".json")]
            return "".join(f"{line}\n" for line in ["list", *files]) if self.exists(folder) else "none\n"
        if command.startswith("find "):
            words = shlex.split(command)
            if words[2:] == ["-type", "f", "-exec", "stat", "-c", "%s %n", "{}", "+"]:
                asked, inside = words[1], f"{self._real(words[1])}/"  # it prints the folder by the name it was given
                files = [(path, data) for path, data in self.remote_files.items() if path.startswith(inside)]
                return "".join(f"{len(data)} {asked}/{path.removeprefix(inside)}\n" for path, data in files)
        if command.startswith("df -k ") and len(command.split()) == 3:
            return ("Filesystem     1K-blocks     Used Available Use% Mounted on\n"
                    f"/dev/fuse      112345678 {112345678 - self.free // 1024} {self.free // 1024}  42% /storage/emulated\n")
        raise AssertionError(f"FakeDevice: unexpected shell command {command!r}")

    def _real(self, path: str) -> str:
        """The path a file or folder was made with, where `shared_storage` finds it by another; a part that isn't there as it is."""
        if not self.shared_storage or not path.startswith("/"):
            return path
        real, known = "", [*self.remote_files, *self.remote_dirs]
        for part in re.sub("^/sdcard(?=/|$)", "/storage/emulated/0", re.sub("/+", "/", path)).strip("/").split("/"):
            here = {each[len(real) + 1 :].split("/")[0] for each in known if each.startswith(f"{real}/")}
            real += "/" + next((name for name in sorted(here) if name.casefold() == part.casefold()), part)
        return real

    def _on_files(self, words: list[str]) -> str | None:
        """What one command on files does and prints; None for a command this device doesn't know."""
        words = [self._real(word) for word in words]
        if words[0] == "mkdir" and len(words) == 3:
            self.remote_dirs.add(words[2])
            return ""
        if words[0] == "cp" and len(words) == 3 and not words[1].startswith("-"):
            self.remote_files[words[2]] = self.remote_files[words[1]]
            return ""
        if words[:3] == ["stat", "-c", "%s"] and len(words) == 4:
            return f"{len(self.remote_files[words[3]])}\n"
        if words[:2] == ["rm", "-f"] and len(words) == 3 and words[2].endswith(".reap-tmp"):
            if self.remote_files.pop(words[2], None) is not None:
                self.deleted.append(words[2])
            return ""
        if words[:2] == ["rm", "-rf"] and len(words) == 3 and words[2].endswith(".reap-tmp"):
            gone = [path for path in self.remote_files if path == words[2] or path.startswith(words[2] + "/")]
            self.deleted += gone
            for path in gone:
                del self.remote_files[path]
            self.remote_dirs -= {path for path in self.remote_dirs if path == words[2] or path.startswith(words[2] + "/")}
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
        """As adb does, a folder goes into one that is there, under its own name, and else is the one named."""
        if Path(local).is_dir():
            into = f"{remote}/{Path(local).name}" if self.exists(remote) else remote
            for each in sorted(path for path in Path(local).rglob("*") if path.is_file()):
                self.push(each, f"{into}/{each.relative_to(local).as_posix()}")
            return
        self.pushed[remote] = self.remote_files[self._real(remote)] = Path(local).read_bytes()

    def pull(self, remote: str, local: Path) -> None:
        self.pulled.append((remote, Path(local)))
        Path(local).write_bytes(self.remote_files[self._real(remote)])

    def read(self, remote: str) -> bytes:
        self.reads.append(remote)
        if self._real(remote) not in self.remote_files:
            raise MissingFile(f"{self.connection_id}: {remote} doesn't exist")
        return self.remote_files[self._real(remote)]

    def exists(self, remote: str) -> bool:
        files, remote = self.remote_files, self._real(remote)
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
    n-th new install, and `userId=` 10000 + n, as Android numbers apps; its `targetSdk=` and `requested permissions:` are the APK's. Grants take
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
                asks = "".join(f"      {permission.name}\n" for permission in info.permissions)
                self.dumpsys[info.package] = (
                    f"    userId={10000 + self.new_installs}\n"
                    f"    versionCode={info.version_code} minSdk={info.min_sdk} targetSdk={info.target_sdk}\n"
                    f"    versionName={info.version_name}\n    firstInstallTime=2026-10-12 11:00:{self.new_installs:02d}\n"
                    + (f"    requested permissions:\n{asks}" if asks else "")
                )
            self.packages[info.package] = info.version_code
        return result
