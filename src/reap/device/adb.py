"""Every adb call reap makes goes through this module (docs/spec.md feature 10 depends on it)."""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Protocol, Sequence

from reap.errors import DeviceError

Runner = Callable[[Sequence[str]], subprocess.CompletedProcess]

_FAILURE_CODE = re.compile(r"\b(INSTALL_[A-Z_]+)\b")
_NO_SERIAL = "(no serial number)"


def _subprocess_runner(args: Sequence[str]) -> subprocess.CompletedProcess:
    # adb speaks UTF-8 whatever the computer's locale is (cp1252 on Windows); a bad byte must not crash reap.
    return subprocess.run(
        list(args), capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
    )


@dataclass(frozen=True)
class AdbEntry:
    connection_id: str
    state: str
    description: str


@dataclass(frozen=True)
class InstallResult:
    ok: bool
    output: str

    @property
    def failure_code(self) -> str | None:
        if self.ok:
            return None
        match = _FAILURE_CODE.search(self.output)
        return match.group(1) if match else None


class DeviceLike(Protocol):
    connection_id: str

    def shell(self, command: str) -> str: ...

    def push(self, local: Path, remote: str) -> None: ...

    def pull(self, remote: str, local: Path) -> None: ...

    def install(self, apk: Path) -> InstallResult: ...


def parse_devices(output: str) -> list[AdbEntry]:
    entries = []
    for raw in output.splitlines():
        line = raw.strip()
        if not line or line.startswith("*") or line.startswith("List of devices"):
            continue
        if line.startswith(_NO_SERIAL):
            connection_id, words = _NO_SERIAL, line[len(_NO_SERIAL) :].split()
        else:
            connection_id, *words = line.split()
        if not words:
            continue
        if words[:2] == ["no", "permissions"]:
            # adb's only state of more than one word, followed by its help text: "no permissions (...); see [...]"
            state, rest = "no permissions", words[2:]
        else:
            state, rest = words[0], words[1:]
        entries.append(AdbEntry(connection_id, state, " ".join(rest)))
    return entries


class Adb:
    def __init__(self, runner: Runner = _subprocess_runner, executable: str = "adb"):
        self._runner = runner
        self._exe = executable

    def run(self, *args: str) -> subprocess.CompletedProcess:
        try:
            return self._runner([self._exe, *args])
        except FileNotFoundError as exc:
            raise DeviceError("adb not found on PATH; install Android platform-tools") from exc
        except OSError as exc:
            raise DeviceError(f"adb could not be run: {exc}") from exc

    def version(self) -> str | None:
        try:
            result = self._runner([self._exe, "version"])
        except OSError:
            return None
        lines = result.stdout.splitlines()
        return lines[0] if result.returncode == 0 and lines else None

    def devices(self) -> list[AdbEntry]:
        result = self.run("devices", "-l")
        if result.returncode != 0:
            raise DeviceError(f"`adb devices` failed: {result.stderr.strip()}")
        return parse_devices(result.stdout)

    def device(self, connection_id: str) -> AdbDevice:
        return AdbDevice(self, connection_id)


class AdbDevice:
    def __init__(self, adb: Adb, connection_id: str):
        self._adb = adb
        self.connection_id = connection_id

    def _run(self, *args: str) -> subprocess.CompletedProcess:
        return self._adb.run("-s", self.connection_id, *args)

    def _check(self, result: subprocess.CompletedProcess, what: str) -> None:
        if result.returncode != 0:
            detail = (result.stderr or result.stdout).strip()
            raise DeviceError(f"{self.connection_id}: {what} failed: {detail}")

    def shell(self, command: str) -> str:
        result = self._run("shell", command)
        self._check(result, f"`{command}`")
        return result.stdout

    def push(self, local: Path, remote: str) -> None:
        self._check(self._run("push", str(local), remote), f"push {local} -> {remote}")

    def pull(self, remote: str, local: Path) -> None:
        self._check(self._run("pull", remote, str(local)), f"pull {remote}")

    def install(self, apk: Path) -> InstallResult:
        result = self._run("install", "-r", str(apk))
        output = (result.stdout + result.stderr).strip()
        return InstallResult(ok=result.returncode == 0 and "Success" in output, output=output)
