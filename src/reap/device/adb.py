"""Every adb call reap makes goes through this module (docs/spec.md feature 10 depends on it)."""

from __future__ import annotations

import re
import shlex
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator, Protocol, Sequence

from reap.errors import DeviceError

Runner = Callable[[Sequence[str]], subprocess.CompletedProcess]
Spawner = Callable[[Sequence[str]], subprocess.Popen]

_FAILURE_CODE = re.compile(r"\b(INSTALL_[A-Z_]+)\b")
_NO_SERIAL = "(no serial number)"


def _subprocess_runner(args: Sequence[str]) -> subprocess.CompletedProcess:
    # adb speaks UTF-8 whatever the computer's locale is (cp1252 on Windows); a bad byte must not crash reap.
    return subprocess.run(
        list(args), capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
    )


def _subprocess_binary_runner(args: Sequence[str]) -> subprocess.CompletedProcess:
    # A file's bytes as they are: no decoding, so nothing is replaced.
    return subprocess.run(list(args), capture_output=True, check=False)


def _subprocess_spawner(args: Sequence[str]) -> subprocess.Popen:
    # Line-buffered text, errors folded into stdout: a reader that wants each line as it arrives.
    return subprocess.Popen(
        list(args), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", bufsize=1
    )


class MissingFile(DeviceError):
    """A file reap went to read isn't on the device, or the shell can't read it (`exists` tells the two apart)."""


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

    def stream(self, command: str, seconds: int) -> Iterator[str]: ...

    def push(self, local: Path, remote: str) -> None: ...

    def pull(self, remote: str, local: Path) -> None: ...

    def read(self, remote: str) -> bytes: ...

    def exists(self, remote: str) -> bool: ...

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
    def __init__(
        self,
        runner: Runner = _subprocess_runner,
        executable: str = "adb",
        spawner: Spawner = _subprocess_spawner,
        binary_runner: Runner = _subprocess_binary_runner,
    ):
        self._runner = runner
        self._binary_runner = binary_runner
        self._spawner = spawner
        self._exe = executable

    def _call(self, runner: Runner, args: Sequence[str]) -> subprocess.CompletedProcess:
        try:
            return runner([self._exe, *args])
        except FileNotFoundError as exc:
            raise DeviceError("adb not found on PATH; install Android platform-tools") from exc
        except OSError as exc:
            raise DeviceError(f"adb could not be run: {exc}") from exc

    def run(self, *args: str) -> subprocess.CompletedProcess:
        return self._call(self._runner, args)

    def run_bytes(self, *args: str) -> subprocess.CompletedProcess:
        """`run` with stdout and stderr as bytes, for a file's contents."""
        return self._call(self._binary_runner, args)

    def version(self) -> str | None:
        try:
            result = self._runner([self._exe, "version"])
        except OSError:
            return None
        lines = result.stdout.splitlines()
        return lines[0] if result.returncode == 0 and lines else None

    def spawn(self, *args: str) -> subprocess.Popen:
        try:
            return self._spawner([self._exe, *args])
        except FileNotFoundError as exc:
            raise DeviceError("adb not found on PATH; install Android platform-tools") from exc
        except OSError as exc:
            raise DeviceError(f"adb could not be run: {exc}") from exc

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

    def stream(self, command: str, seconds: int) -> Iterator[str]:
        """The command's output line by line as it arrives, for a reader that wants the next event rather than a
        window of them (`getevent` on a pad's node). The device's own `timeout` ends the command after `seconds`
        when nobody reads to the end; closing the iterator ends it sooner. The process is started here, before the
        first line is asked for, so a prompt posted after the call can't miss what's pressed right after it."""
        proc = self._adb.spawn("-s", self.connection_id, "shell", f"timeout {int(seconds)} {command}")

        def lines() -> Iterator[str]:
            try:
                assert proc.stdout is not None
                for line in proc.stdout:
                    yield line.rstrip("\r\n")
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        proc.kill()

        return lines()

    def push(self, local: Path, remote: str) -> None:
        self._check(self._run("push", str(local), remote), f"push {local} -> {remote}")

    def pull(self, remote: str, local: Path) -> None:
        self._check(self._run("pull", remote, str(local)), f"pull {remote}")

    def _test(self, remote: str, *flags: str) -> bool:
        """Whether every `[ <flag> <remote> ]` test holds on the device."""
        tests = " && ".join(f"[ {flag} {shlex.quote(remote)} ]" for flag in flags)
        return self.shell(f"{tests} && echo yes || echo no").strip() == "yes"

    def read(self, remote: str) -> bytes:
        """A file's bytes, through `exec-out cat`, which copes with any byte. `exec-out` carries no exit status and
        folds the device's stderr into the stream, so a file that isn't there, or that the shell can't read, is told
        by `[ -f ] && [ -r ]` first, as `MissingFile`. adb hands `exec-out`'s first argument to the device's `sh -c`
        as it is, so the path is quoted here."""
        if not self._test(remote, "-f", "-r"):
            raise MissingFile(f"{self.connection_id}: {remote} doesn't exist, or can't be read")
        result = self._adb.run_bytes("-s", self.connection_id, "exec-out", f"cat {shlex.quote(remote)}")
        if result.returncode != 0:
            # never what came on stdout: that is the file's text, and a device lost part way through leaves the start of it
            detail = result.stderr.decode("utf-8", "replace").strip() or f"exit {result.returncode}"
            raise DeviceError(f"{self.connection_id}: reading {remote} failed: {detail}")
        return result.stdout

    def exists(self, remote: str) -> bool:
        """Whether a file or folder is there."""
        return self._test(remote, "-e")

    def install(self, apk: Path) -> InstallResult:
        result = self._run("install", "-r", str(apk))
        output = (result.stdout + result.stderr).strip()
        return InstallResult(ok=result.returncode == 0 and "Success" in output, output=output)
