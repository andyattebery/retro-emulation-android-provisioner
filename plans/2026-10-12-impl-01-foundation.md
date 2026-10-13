# Foundation Implementation Plan

**Status:** done 2026-10-12. Commits `9509036` (Tasks 1–9), `f8a2dc9` (10), `f176e3a` (11), `8a2d9da` (12), `09fa053` (final-review fixes). Rulings and deviations: `tasks/2026-10-12-impl-01-run.md`.

> **How to run this plan:** in the main session, task by task, with superpowers:executing-plans, so the user can answer questions and react as it goes. Not with subagents (the user's choice, 2026-10-12). Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the `reap` package skeleton, the single ADB device layer, the built-in data, and the seven-tier config waterfall, exposed through `reap devices`, `reap config show` and `reap doctor`.

**Architecture:** A `src/`-layout Python package. Every ADB call goes through `reap/device/adb.py`. Device facts are parsed from one `getprop` dump. The built-in data lives in two YAML files inside the package. The config is plain nested dicts, merged layer by layer, with the source of every leaf recorded so `config show` can name the tier. Commands are small modules registered in `reap/cli.py`. Where code goes and what may import what is in `docs/architecture.md`; Task 12 enforces its layer table.

**Tech Stack:** Python ≥3.11, PyYAML, pytest, uv (`uv run pytest`), hatchling.

**Spec:** `docs/spec.md` (features 1–4, 10, 11); details in `docs/topics/configuration.md`, `docs/topics/defaults.md`, `docs/topics/cli.md`, `docs/topics/devices.md#how-a-device-is-identified`. Code layout and the layer table are in `docs/architecture.md`.

**Prerequisite:** impl-00 Task 1 is done. It reads the model strings and SoC part numbers from the devices and writes them into Task 4's `profiles.yaml` and `defaults.yaml` blocks below.

## Global Constraints

- Python 3.11 or later. Runtime dependency: `PyYAML>=6.0` only. Test dependency: `pytest>=8`.
- Runs on Windows, macOS and Linux. Use `pathlib` for paths, and don't build shell strings for the computer's shell. ADB is invoked as an argument list.
- Every ADB call goes through `reap/device/adb.py`, and the tests never call a real `adb`. They use `tests/fakes.py`.
- Device identity is `ro.serialno` (`docs/topics/devices.md#how-a-device-is-identified`).
- The seven tiers, the merge rules and the validation rules are exactly as in `docs/topics/configuration.md`. If code and that doc disagree, the doc wins. Change the doc first if it is wrong.
- User-facing errors are `ReapError` subclasses, printed as `reap: error: <message>` with exit code 1 (`docs/topics/cli.md#exit-codes`).
- Layers: every import follows `docs/architecture.md#layers`, from Task 1 on. Task 12 adds `tests/test_architecture.py`, which enforces it. A new package or top-level module goes into the layer table in the same change.
- Git: work on `main`; one workflow runs at a time, so no branches. Commit a task when its work is useful by itself. That is the user's standing rule (2026-10-12): "if the work unit actually is useful by itself then commit". Quote it when committing, and skip the commit step for a task that isn't useful alone.

## Review Focus

The inputs most likely to bite a real user that no task would otherwise test:

1. **A numeric serial in `config.yaml`** (`serial: 12345678` without quotes, which YAML reads as an int). It should still match. Test added in Task 6, `test_numeric_match_values_match`.
2. **An empty `config.yaml`, or no file at all.** It should mean "no user settings", not crash. Test in Task 7, `test_empty_and_missing_user_config_mean_no_settings`.
3. **Switching a RetroArch system to a standalone app.** The inherited `core` must be ignored and shown as unused, not rejected. Tests in Task 8, `test_core_is_ignored_when_emulator_is_not_retroarch`, and Task 10, `test_unused_core_is_marked`.
4. **A device with `ro.soc.model` that's empty or unlisted.** It should match no chipset tier and say so, not crash. Tests in Task 6, `test_unknown_or_empty_soc_has_no_family`, and Task 9, `test_devices_lists_unknown_family`.
5. **Two devices connected without `-d`.** reap must refuse and list the serials, never pick one. Test in Task 9, `test_select_refuses_to_guess_between_devices`.

---

### Task 1: Package scaffold, errors, workspace, CLI dispatch

**Files:**
- Create: `pyproject.toml`
- Create: `src/reap/__init__.py`
- Create: `src/reap/__main__.py`
- Create: `src/reap/errors.py`
- Create: `src/reap/workspace.py`
- Create: `src/reap/context.py`
- Create: `src/reap/cli.py`
- Create: `tests/__init__.py`
- Create: `tests/test_cli.py`
- Modify: `.gitignore`

**Interfaces:**
- Produces:
  - `reap.__version__: str`
  - `reap.errors.ReapError`, `ConfigError(ReapError)`, `DeviceError(ReapError)`
  - `reap.workspace.Workspace(root: Path)`, with `.config_path`, `.var`, `.cache`, `.device_dir(serial) -> Path` and `.extra_apks_dir(configured: str) -> Path`
  - `reap.context.Context(workspace, adb, out, err)`
  - `reap.cli.commands() -> dict[str, tuple[AddParser, Run]]`, where `AddParser = Callable[[subparsers], None]` and `Run = Callable[[Context, argparse.Namespace], int]`
  - `reap.cli.main(argv=None, *, adb=None, out=None, err=None) -> int`

- [x] **Step 1: Write the project files**

`pyproject.toml`:

```toml
[build-system]
requires = ["hatchling>=1.25"]
build-backend = "hatchling.build"

[project]
name = "reap"
version = "0.1.0"
description = "Install and configure emulation apps on Android retro handhelds over ADB"
requires-python = ">=3.11"
dependencies = ["PyYAML>=6.0"]

[project.scripts]
reap = "reap.cli:main"

[dependency-groups]
dev = ["pytest>=8"]

[tool.hatch.build.targets.wheel]
packages = ["src/reap"]

[tool.pytest.ini_options]
testpaths = ["tests"]
```

`src/reap/__init__.py`:

```python
"""reap: install and configure emulation apps on Android retro handhelds over ADB."""

__version__ = "0.1.0"
```

`src/reap/__main__.py`:

```python
from reap.cli import main

raise SystemExit(main())
```

`tests/__init__.py`: an empty file. It makes `tests.fakes` importable in later tasks.

Append to `.gitignore`:

```
# APKs the user supplies (may be paid software; never committed)
extra-apks/
```

- [x] **Step 2: Write the failing tests**

`tests/test_cli.py`:

```python
import io
from pathlib import Path

import pytest

from reap import __version__, cli
from reap.errors import ReapError
from reap.workspace import Workspace


def test_version_flag(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["--version"])
    assert exit_info.value.code == 0
    assert capsys.readouterr().out.strip() == f"reap {__version__}"


def test_reap_error_is_reported_and_exits_1(monkeypatch):
    def add(sub):
        sub.add_parser("boom")

    def run(ctx, args):
        raise ReapError("something specific went wrong")

    monkeypatch.setattr(cli, "commands", lambda: {"boom": (add, run)})
    err = io.StringIO()
    assert cli.main(["boom"], adb=object(), err=err) == 1
    assert err.getvalue() == "reap: error: something specific went wrong\n"


def test_workspace_option_sets_the_root(monkeypatch, tmp_path):
    seen = {}

    def add(sub):
        sub.add_parser("where")

    def run(ctx, args):
        seen["root"] = ctx.workspace.root
        return 0

    monkeypatch.setattr(cli, "commands", lambda: {"where": (add, run)})
    assert cli.main(["--workspace", str(tmp_path), "where"], adb=object()) == 0
    assert seen["root"] == tmp_path.resolve()


def test_workspace_paths(tmp_path):
    ws = Workspace(tmp_path)
    assert ws.config_path == tmp_path / "config.yaml"
    assert ws.cache == tmp_path / "var" / "cache"
    assert ws.device_dir("ABC") == tmp_path / "var" / "devices" / "ABC"
    assert ws.extra_apks_dir("extra-apks") == tmp_path / "extra-apks"
    elsewhere = tmp_path / "elsewhere"
    assert ws.extra_apks_dir(str(elsewhere)) == elsewhere
```

- [x] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest tests/test_cli.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.cli'`.

- [x] **Step 4: Write the implementation**

`src/reap/errors.py`:

```python
class ReapError(Exception):
    """An error reap reports to the user and stops on (exit code 1)."""


class ConfigError(ReapError):
    """config.yaml or the built-in data is invalid."""


class DeviceError(ReapError):
    """adb failed, or there is no usable device."""
```

`src/reap/workspace.py`:

```python
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Workspace:
    """The folder reap works in (docs/topics/cli.md#workspace)."""

    root: Path

    @property
    def config_path(self) -> Path:
        return self.root / "config.yaml"

    @property
    def var(self) -> Path:
        return self.root / "var"

    @property
    def cache(self) -> Path:
        return self.var / "cache"

    def device_dir(self, serial: str) -> Path:
        return self.var / "devices" / serial

    def extra_apks_dir(self, configured: str) -> Path:
        path = Path(configured)
        return path if path.is_absolute() else self.root / path
```

`src/reap/context.py`:

```python
from dataclasses import dataclass
from typing import Any, TextIO

from reap.workspace import Workspace


@dataclass
class Context:
    """What every command gets: where it works, how it reaches devices, where it prints."""

    workspace: Workspace
    adb: Any
    out: TextIO
    err: TextIO
```

`src/reap/cli.py`:

```python
"""The `reap` command line: parsing and dispatch (docs/topics/cli.md)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Callable, TextIO

from reap import __version__
from reap.context import Context
from reap.errors import ReapError
from reap.workspace import Workspace

AddParser = Callable[[Any], None]
Run = Callable[[Context, argparse.Namespace], int]


def commands() -> dict[str, tuple[AddParser, Run]]:
    """Every subcommand: name -> (adds its parser, runs it). Later tasks add entries here."""
    return {}


def build_parser(table: dict[str, tuple[AddParser, Run]]) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="reap",
        description="Install and configure emulation apps on Android retro handhelds over ADB.",
    )
    parser.add_argument("--version", action="version", version=f"reap {__version__}")
    parser.add_argument(
        "--workspace",
        type=Path,
        default=None,
        help="folder holding config.yaml, extra-apks/ and var/ (default: current directory)",
    )
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")
    for add_parser, _run in table.values():
        add_parser(sub)
    return parser


def main(
    argv: list[str] | None = None,
    *,
    adb: Any = None,
    out: TextIO | None = None,
    err: TextIO | None = None,
) -> int:
    table = commands()
    parser = build_parser(table)
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help(out or sys.stdout)
        return 1
    if adb is None:
        from reap.device.adb import Adb

        adb = Adb()
    ctx = Context(
        workspace=Workspace((args.workspace or Path.cwd()).resolve()),
        adb=adb,
        out=out or sys.stdout,
        err=err or sys.stderr,
    )
    _add, run = table[args.command]
    try:
        return run(ctx, args)
    except ReapError as exc:
        print(f"reap: error: {exc}", file=ctx.err)
        return 1
```

- [x] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest tests/test_cli.py -v`
Expected: 4 passed.

- [x] **Step 6: Commit (only with authorization)**

```bash
git add pyproject.toml src/reap tests/__init__.py tests/test_cli.py .gitignore
git commit -m "feat: reap package skeleton and CLI dispatch"
```

---

### Task 2: The ADB device layer

**Files:**
- Create: `src/reap/device/__init__.py` (empty)
- Create: `src/reap/device/adb.py`
- Create: `tests/test_adb.py`

**Interfaces:**
- Consumes: `reap.errors.DeviceError`.
- Produces:
  - `reap.device.adb.AdbEntry(connection_id: str, state: str, description: str)`
  - `reap.device.adb.InstallResult(ok: bool, output: str)`, with `.failure_code -> str | None`
  - `reap.device.adb.parse_devices(output: str) -> list[AdbEntry]`
  - `reap.device.adb.Adb(runner=subprocess runner, executable="adb")`, with `.run(*args)`, `.version() -> str | None`, `.devices() -> list[AdbEntry]` and `.device(connection_id) -> AdbDevice`
  - `reap.device.adb.AdbDevice`, with `.connection_id`, `.shell(command) -> str`, `.push(local, remote)`, `.pull(remote, local)` and `.install(apk) -> InstallResult`
  - `reap.device.adb.DeviceLike` (the Protocol that `AdbDevice` and the test fake both satisfy)

- [x] **Step 1: Write the failing tests**

`tests/test_adb.py`:

```python
import subprocess

import pytest

from reap.device.adb import Adb, AdbEntry, parse_devices
from reap.errors import DeviceError


def completed(returncode=0, stdout="", stderr=""):
    return subprocess.CompletedProcess([], returncode, stdout, stderr)


class Recorder:
    """A runner that records each argument list and replays canned results."""

    def __init__(self, *results):
        self.calls = []
        self._results = list(results)

    def __call__(self, args):
        self.calls.append(list(args))
        return self._results.pop(0) if self._results else completed()


def test_parse_devices_reads_states_and_skips_noise():
    output = (
        "* daemon not running; starting now at tcp:5037\n"
        "* daemon started successfully\n"
        "List of devices attached\n"
        "ABC123         device usb:1-1 product:x model:RP5 device:y transport_id:3\n"
        "192.168.1.5:41235 unauthorized transport_id:4\n"
        "\n"
    )
    assert parse_devices(output) == [
        AdbEntry("ABC123", "device", "usb:1-1 product:x model:RP5 device:y transport_id:3"),
        AdbEntry("192.168.1.5:41235", "unauthorized", "transport_id:4"),
    ]


def test_missing_adb_is_reported_not_crashed():
    def runner(args):
        raise FileNotFoundError("adb")

    adb = Adb(runner=runner)
    assert adb.version() is None
    with pytest.raises(DeviceError, match="platform-tools"):
        adb.devices()


def test_version_is_the_first_line():
    adb = Adb(runner=Recorder(completed(stdout="Android Debug Bridge version 1.0.41\nVersion 36\n")))
    assert adb.version() == "Android Debug Bridge version 1.0.41"


def test_shell_targets_the_connection_id():
    rec = Recorder(completed(stdout="hello\n"))
    dev = Adb(runner=rec).device("ABC123")
    assert dev.shell("echo hello") == "hello\n"
    assert rec.calls == [["adb", "-s", "ABC123", "shell", "echo hello"]]


def test_shell_failure_names_the_command():
    dev = Adb(runner=Recorder(completed(returncode=1, stderr="boom"))).device("ABC123")
    with pytest.raises(DeviceError, match="echo hi"):
        dev.shell("echo hi")


def test_install_reports_the_failure_code(tmp_path):
    apk = tmp_path / "a.apk"
    apk.write_bytes(b"x")
    rec = Recorder(
        completed(
            returncode=1,
            stdout="Performing Streamed Install\n",
            stderr="adb: failed to install a.apk: Failure [INSTALL_FAILED_UPDATE_INCOMPATIBLE: "
            "Existing package com.x signatures do not match newer version; ignoring!]\n",
        )
    )
    result = Adb(runner=rec).device("ABC123").install(apk)
    assert rec.calls == [["adb", "-s", "ABC123", "install", "-r", str(apk)]]
    assert result.ok is False
    assert result.failure_code == "INSTALL_FAILED_UPDATE_INCOMPATIBLE"


def test_install_success_has_no_failure_code(tmp_path):
    apk = tmp_path / "a.apk"
    apk.write_bytes(b"x")
    result = Adb(runner=Recorder(completed(stdout="Performing Streamed Install\nSuccess\n"))).device("X").install(apk)
    assert result.ok is True
    assert result.failure_code is None


def test_push_and_pull_failures_raise(tmp_path):
    dev = Adb(runner=Recorder(completed(returncode=1, stderr="no space"), completed(returncode=1, stderr="no file"))).device("X")
    with pytest.raises(DeviceError, match="no space"):
        dev.push(tmp_path / "a", "/data/local/tmp/reap/a")
    with pytest.raises(DeviceError, match="no file"):
        dev.pull("/data/app/x/base.apk", tmp_path / "base.apk")
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_adb.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.device'`.

- [x] **Step 3: Write the implementation**

`src/reap/device/__init__.py`: an empty file.

`src/reap/device/adb.py`:

```python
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


def _subprocess_runner(args: Sequence[str]) -> subprocess.CompletedProcess:
    return subprocess.run(list(args), capture_output=True, text=True, check=False)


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
        parts = line.split(None, 2)
        if len(parts) < 2:
            continue
        entries.append(AdbEntry(parts[0], parts[1], parts[2] if len(parts) == 3 else ""))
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

    def version(self) -> str | None:
        try:
            result = self._runner([self._exe, "version"])
        except FileNotFoundError:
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
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_adb.py -v`
Expected: 8 passed.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/device tests/test_adb.py
git commit -m "feat: adb device layer"
```

---

### Task 3: Device facts, and the fake device used by every later test

**Files:**
- Create: `src/reap/device/facts.py`
- Create: `tests/fakes.py`
- Create: `tests/test_facts.py`

**Interfaces:**
- Consumes: `DeviceLike`, `InstallResult`, `AdbEntry` (Task 2); `DeviceError`.
- Produces:
  - `reap.device.facts.DeviceFacts(connection_id, serial, manufacturer, model, codename, soc_model, abis: tuple[str, ...], sdk: int, gles_major: int)`, where `codename` is `ro.product.device`
  - `reap.device.facts.PackageInfo(version_name, first_install_time, primary_cpu_abi)`
  - parsers: `parse_getprop(output) -> dict[str, str]`, `parse_package_list(output) -> dict[str, int]`, `parse_dumpsys_package(output) -> PackageInfo | None`
  - device readers: `read_facts(dev) -> DeviceFacts`, `installed_packages(dev) -> dict[str, int]`, `package_info(dev, package) -> PackageInfo | None`
  - `tests.fakes.FakeDevice(connection_id="FAKE1", props=None, packages=None, dumpsys=None)`, with:
    - `.on(prefix, handler)` to register a shell handler;
    - recordings: `.commands`, `.pushed` (remote → bytes), `.pulled`, `.installed` (list of Paths);
    - canned results: `.install_outputs` (APK file name → InstallResult) and `.remote_files` (remote → bytes, served by `pull`)
  - `tests.fakes.FakeAdb(devices, states=None, version="Android Debug Bridge version 1.0.41")`
  - `tests.fakes.device_props(**overrides) -> dict[str, str]`

- [x] **Step 1: Write the test helpers**

`tests/fakes.py`:

```python
"""Stand-ins for adb. Every later test drives reap through these, never through a real device."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from reap.device.adb import AdbEntry, InstallResult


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
    """A scripted device. A shell command with no handler fails the test, so nothing goes unnoticed."""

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
        self._handlers: list[tuple[str, Callable[[str], str]]] = []

    def on(self, prefix: str, handler: Callable[[str], str]) -> None:
        self._handlers.append((prefix, handler))
        self._handlers.sort(key=lambda item: len(item[0]), reverse=True)

    def shell(self, command: str) -> str:
        self.commands.append(command)
        for prefix, handler in self._handlers:
            if command.startswith(prefix):
                return handler(command)
        if command == "getprop":
            return "".join(f"[{key}]: [{value}]\n" for key, value in self.props.items())
        if command == "pm list packages --show-versioncode":
            return "".join(f"package:{p} versionCode:{v}\n" for p, v in self.packages.items())
        if command.startswith("dumpsys package "):
            package = command.split()[-1]
            return self.dumpsys.get(package, f"Unable to find package: {package}\n")
        raise AssertionError(f"FakeDevice: unexpected shell command {command!r}")

    def push(self, local: Path, remote: str) -> None:
        self.pushed[remote] = Path(local).read_bytes()

    def pull(self, remote: str, local: Path) -> None:
        self.pulled.append((remote, Path(local)))
        Path(local).write_bytes(self.remote_files[remote])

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
```

- [x] **Step 2: Write the failing tests**

`tests/test_facts.py`:

```python
import pytest

from reap.device.facts import (
    DeviceFacts,
    PackageInfo,
    installed_packages,
    package_info,
    parse_dumpsys_package,
    parse_getprop,
    parse_package_list,
    read_facts,
)
from reap.errors import DeviceError
from tests.fakes import FakeDevice, device_props


def test_parse_getprop():
    output = "[ro.serialno]: [ABC123]\n[ro.soc.model]: [SM8550]\n[empty.prop]: []\n"
    assert parse_getprop(output) == {"ro.serialno": "ABC123", "ro.soc.model": "SM8550", "empty.prop": ""}


def test_read_facts():
    assert read_facts(FakeDevice()) == DeviceFacts(
        connection_id="FAKE1",
        serial="THOR0001",
        manufacturer="AYN",
        model="TestThor",
        codename="thor",
        soc_model="SM8550",
        abis=("arm64-v8a",),
        sdk=34,
        gles_major=3,
    )


def test_read_facts_splits_the_abi_list():
    facts = read_facts(FakeDevice(props=device_props(**{"ro.product.cpu.abilist": "arm64-v8a,armeabi-v7a,armeabi"})))
    assert facts.abis == ("arm64-v8a", "armeabi-v7a", "armeabi")


def test_read_facts_needs_a_serial():
    with pytest.raises(DeviceError, match="ro.serialno"):
        read_facts(FakeDevice(props=device_props(**{"ro.serialno": ""})))


def test_missing_sdk_and_gles_read_as_zero():
    props = device_props()
    del props["ro.opengles.version"]
    del props["ro.build.version.sdk"]
    facts = read_facts(FakeDevice(props=props))
    assert (facts.sdk, facts.gles_major) == (0, 0)


def test_parse_package_list():
    output = "package:com.retroarch.aarch64 versionCode:1597175272\npackage:org.ppsspp.ppsspp versionCode:119030000\n"
    assert parse_package_list(output) == {"com.retroarch.aarch64": 1597175272, "org.ppsspp.ppsspp": 119030000}


def test_installed_packages_reads_the_device():
    dev = FakeDevice(packages={"org.ppsspp.ppsspp": 7})
    assert installed_packages(dev) == {"org.ppsspp.ppsspp": 7}


def test_parse_dumpsys_package():
    output = (
        "Packages:\n"
        "  Package [com.retroarch.aarch64] (1a2b3c):\n"
        "    versionCode=1597175272 minSdk=21 targetSdk=34\n"
        "    versionName=1.22.2\n"
        "    primaryCpuAbi=arm64-v8a\n"
        "    firstInstallTime=2026-10-12 11:00:01\n"
    )
    assert parse_dumpsys_package(output) == PackageInfo(
        version_name="1.22.2", first_install_time="2026-10-12 11:00:01", primary_cpu_abi="arm64-v8a"
    )


def test_package_info_for_a_missing_package_is_none():
    assert parse_dumpsys_package("Unable to find package: com.nope\n") is None
    assert package_info(FakeDevice(), "com.nope") is None
```

- [x] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest tests/test_facts.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.device.facts'`.

- [x] **Step 4: Write the implementation**

`src/reap/device/facts.py`:

```python
"""What reap reads from a device (docs/topics/install.md#device-facts, docs/topics/devices.md)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from reap.device.adb import DeviceLike
from reap.errors import DeviceError

_PROP_LINE = re.compile(r"^\[(?P<key>[^\]]+)\]: \[(?P<value>.*)\]$")
_PACKAGE_LINE = re.compile(r"^package:(?P<package>\S+) versionCode:(?P<code>\d+)$")
_DUMPSYS_KEYS = ("versionName", "firstInstallTime", "primaryCpuAbi")


@dataclass(frozen=True)
class DeviceFacts:
    connection_id: str
    serial: str
    manufacturer: str
    model: str
    codename: str  # ro.product.device
    soc_model: str
    abis: tuple[str, ...]
    sdk: int
    gles_major: int


@dataclass(frozen=True)
class PackageInfo:
    version_name: str
    first_install_time: str
    primary_cpu_abi: str


def parse_getprop(output: str) -> dict[str, str]:
    props: dict[str, str] = {}
    for line in output.splitlines():
        match = _PROP_LINE.match(line.strip())
        if match:
            props[match["key"]] = match["value"]
    return props


def _int(value: str) -> int:
    value = value.strip()
    return int(value) if value.isdigit() else 0


def read_facts(dev: DeviceLike) -> DeviceFacts:
    props = parse_getprop(dev.shell("getprop"))
    serial = props.get("ro.serialno", "").strip()
    if not serial:
        raise DeviceError(
            f"{dev.connection_id}: the device reports no ro.serialno, which reap uses to tell devices apart"
        )
    abilist = props.get("ro.product.cpu.abilist", "")
    return DeviceFacts(
        connection_id=dev.connection_id,
        serial=serial,
        manufacturer=props.get("ro.product.manufacturer", ""),
        model=props.get("ro.product.model", ""),
        codename=props.get("ro.product.device", ""),
        soc_model=props.get("ro.soc.model", ""),
        abis=tuple(abi.strip() for abi in abilist.split(",") if abi.strip()),
        sdk=_int(props.get("ro.build.version.sdk", "")),
        gles_major=_int(props.get("ro.opengles.version", "")) >> 16,
    )


def parse_package_list(output: str) -> dict[str, int]:
    packages: dict[str, int] = {}
    for line in output.splitlines():
        match = _PACKAGE_LINE.match(line.strip())
        if match:
            packages[match["package"]] = int(match["code"])
    return packages


def installed_packages(dev: DeviceLike) -> dict[str, int]:
    return parse_package_list(dev.shell("pm list packages --show-versioncode"))


def parse_dumpsys_package(output: str) -> PackageInfo | None:
    if "Unable to find package" in output:
        return None
    fields: dict[str, str] = {}
    for line in output.splitlines():
        stripped = line.strip()
        for key in _DUMPSYS_KEYS:
            if key not in fields and stripped.startswith(key + "="):
                fields[key] = stripped[len(key) + 1 :]
    if "versionName" not in fields:
        return None
    return PackageInfo(
        version_name=fields["versionName"],
        first_install_time=fields.get("firstInstallTime", ""),
        primary_cpu_abi=fields.get("primaryCpuAbi", ""),
    )


def package_info(dev: DeviceLike, package: str) -> PackageInfo | None:
    return parse_dumpsys_package(dev.shell(f"dumpsys package {package}"))
```

- [x] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest tests/test_facts.py -v`
Expected: 9 passed.

- [x] **Step 6: Commit (only with authorization)**

```bash
git add src/reap/device/facts.py tests/fakes.py tests/test_facts.py
git commit -m "feat: device facts and the fake device"
```

---

### Task 4: Built-in data and its loader

**Files:**
- Create: `src/reap/data/defaults.yaml`
- Create: `src/reap/data/profiles.yaml`
- Create: `src/reap/config/__init__.py` (empty)
- Create: `src/reap/config/builtin.py`
- Create: `tests/test_builtin_data.py`

**Interfaces:**
- Produces: `reap.config.builtin.Builtin(defaults: dict, profiles: list[dict])`; `load_builtin() -> Builtin`; `system_ids(builtin) -> set[str]`.

- [x] **Step 1: Write the data files**

`src/reap/data/defaults.yaml` holds the tables in `docs/topics/defaults.md`. From now on this file is
authoritative, and `docs/topics/defaults.md` points to it (Step 6).

```yaml
# Built-in defaults: tier 1 of the waterfall (docs/topics/configuration.md#the-waterfall).
# docs/topics/defaults.md describes this data. This file is the source of truth.

pack:
  version: latest
  variant: standard

extra_apks:
  dir: extra-apks

obtainium:
  install: true
  import: true

updates:
  apps: true
  cores: true

chipsets:
  snapdragon_865:
    description: Snapdragon 865, Adreno 650
    soc_models: [SM8250]
  snapdragon_8_gen_2:
    description: Snapdragon 8 Gen 2 class, Adreno 740
    soc_models: [SM8550, QCS8550, SG8275]

systems:
  arcade_finalburnneo: {enabled: false, emulator: retroarch, core: fbneo}
  arcade_mame2003plus: {enabled: false, emulator: retroarch, core: mame2003_plus}
  atari_2600: {enabled: false, emulator: retroarch, core: stella}
  atari_5200: {enabled: false, emulator: retroarch, core: a5200}
  atari_7800: {enabled: false, emulator: retroarch, core: prosystem}
  atari_jaguar: {enabled: false, emulator: retroarch, core: virtualjaguar}
  atari_lynx: {enabled: false, emulator: retroarch, core: handy}
  cbs_colecovision: {enabled: false, emulator: retroarch, core: bluemsx}
  commodore_64: {enabled: false, emulator: retroarch, core: vice_x64sc}
  microsoft_xbox: {enabled: false, emulator: xemu}
  microsoft_xbox_360: {enabled: false, emulator: xendroid}
  nec_supergrafx: {enabled: false, emulator: retroarch, core: mednafen_supergrafx}
  nec_turbografx_16: {enabled: false, emulator: retroarch, core: mednafen_pce_fast}
  nec_turbografx_cd: {enabled: false, emulator: retroarch, core: mednafen_pce_fast}
  nintendo_3ds: {enabled: false, emulator: azahar}
  nintendo_64: {enabled: false, emulator: retroarch, core: mupen64plus_next}
  nintendo_ds: {enabled: false, emulator: melonds}
  nintendo_famicom_disk_system: {enabled: false, emulator: retroarch, core: mesen}
  nintendo_game_boy_advance: {enabled: false, emulator: retroarch, core: mgba}
  nintendo_game_boy_color: {enabled: false, emulator: retroarch, core: gambatte}
  nintendo_game_boy: {enabled: false, emulator: retroarch, core: gambatte}
  nintendo_gamecube: {enabled: false, emulator: dolphin}
  nintendo_nes: {enabled: false, emulator: retroarch, core: mesen}
  nintendo_pokemon_mini: {enabled: false, emulator: retroarch, core: pokemini}
  nintendo_snes: {enabled: false, emulator: retroarch, core: snes9x}
  nintendo_super_game_boy: {enabled: false, emulator: retroarch, core: mesen-s}
  nintendo_switch: {enabled: false, emulator: eden}
  nintendo_virtual_boy: {enabled: false, emulator: retroarch, core: mednafen_vb}
  nintendo_wiiu: {enabled: false, emulator: cemu}
  nintendo_wii: {enabled: false, emulator: dolphin}
  pico_8: {enabled: false, emulator: pico8}
  sega_32x: {enabled: false, emulator: retroarch, core: picodrive}
  sega_cd: {enabled: false, emulator: retroarch, core: genesis_plus_gx}
  sega_dreamcast: {enabled: false, emulator: flycast}
  sega_game_gear: {enabled: false, emulator: retroarch, core: genesis_plus_gx}
  sega_genesis: {enabled: false, emulator: retroarch, core: genesis_plus_gx}
  sega_master_system: {enabled: false, emulator: retroarch, core: genesis_plus_gx}
  sega_naomi: {enabled: false, emulator: flycast}
  sega_saturn: {enabled: false, emulator: retroarch, core: yabasanshiro}
  sega_sg_1000: {enabled: false, emulator: retroarch, core: genesis_plus_gx}
  snk_neo_geo: {enabled: false, emulator: retroarch, core: fbneo}
  snk_neo_geo_cd: {enabled: false, emulator: retroarch, core: neocd}
  snk_neo_geo_pocket: {enabled: false, emulator: retroarch, core: mednafen_ngp}
  snk_neo_geo_pocket_color: {enabled: false, emulator: retroarch, core: mednafen_ngp}
  sony_playstation_2: {enabled: false, emulator: nethersx2}
  sony_playstation_3: {enabled: false, emulator: aps3e}
  sony_playstation_portable: {enabled: false, emulator: ppsspp}
  sony_playstation_vita: {enabled: false, emulator: vita3k}
  sony_playstation: {enabled: false, emulator: duckstation}

apps:
  retroarch: {pack_id: "487343354", package: com.retroarch.aarch64, install: false, hold: false}
  duckstation: {pack_id: com.github.stenzek.duckstation, install: false, hold: false}
  nethersx2: {pack_id: xyz.aethersx2.android, install: false, hold: false}
  aps3e: {pack_id: aenu.aps3e, install: false, hold: false}
  ppsspp: {pack_id: org.ppsspp.ppsspp, install: false, hold: false}
  vita3k: {pack_id: org.vita3k.emulator, install: false, hold: false}
  dolphin: {pack_id: org.dolphinemu.dolphinemu, install: false, hold: false}
  cemu: {pack_id: info.cemu.cemu, install: false, hold: false}
  azahar: {pack_id: org.azahar_emu.azahar, install: false, hold: false}
  melonds: {pack_id: me.magnum.melonds, install: false, hold: false}
  watermelonds: {pack_id: me.magnum.melondualds, install: false, hold: false}
  eden: {pack_id: dev.eden.eden_emulator, install: false, hold: false}
  flycast: {pack_id: com.flycast.emulator, install: false, hold: false}
  xemu: {pack_id: com.izzy2lost.x1box, install: false, hold: false}
  xendroid: {pack_id: xendroid.compose, install: false, hold: false}
  pico8: {pack_id: io.wip.pico8, install: false, hold: false}
  obtainium:
    package: dev.imranr.obtainium
    install: false
    hold: false
    source:
      url: https://github.com/ImranR98/Obtainium
      overrideSource: GitHub
      additionalSettings:
        apkFilterRegEx: fdroid
        invertAPKFilter: true
        autoApkFilterByArch: true
        sortMethodChoice: date
        fallbackToOlderReleases: true

cores:
  a5200: {builds: [{id: a5200}]}
  bluemsx: {builds: [{id: bluemsx}]}
  fbneo: {builds: [{id: fbneo}]}
  gambatte: {builds: [{id: gambatte}]}
  genesis_plus_gx: {builds: [{id: genesis_plus_gx}]}
  handy: {builds: [{id: handy}]}
  mame2003_plus: {builds: [{id: mame2003_plus}]}
  mednafen_ngp: {builds: [{id: mednafen_ngp}]}
  mednafen_pce_fast: {builds: [{id: mednafen_pce_fast}]}
  mednafen_supergrafx: {builds: [{id: mednafen_supergrafx}]}
  mednafen_vb: {builds: [{id: mednafen_vb}]}
  mesen: {builds: [{id: mesen}]}
  mesen-s: {builds: [{id: mesen-s}]}
  mgba: {builds: [{id: mgba}]}
  mupen64plus_next:
    builds:
      - {id: mupen64plus_next_gles3, min_gles: 3}
      - {id: mupen64plus_next_gles2}
  neocd: {builds: [{id: neocd}]}
  picodrive: {builds: [{id: picodrive}]}
  pokemini: {builds: [{id: pokemini}]}
  prosystem: {builds: [{id: prosystem}]}
  snes9x: {builds: [{id: snes9x}]}
  stella: {builds: [{id: stella}]}
  vice_x64sc: {builds: [{id: vice_x64sc}]}
  virtualjaguar: {builds: [{id: virtualjaguar}]}
  yabasanshiro: {builds: [{id: yabasanshiro}]}
```

`src/reap/data/profiles.yaml`. impl-00 Task 1 wrote the four `match.model` values below, as read from
the devices. Copy them exactly.

```yaml
# Built-in profiles: tiers 2 (chipset) and 3 (model) of the waterfall.
# docs/topics/defaults.md#model-profiles describes them. The model strings were read from the devices
# by device check 1 (docs/topics/devices.md#open-checks).
profiles:
  - name: thor
    match: {model: "AYN Thor"}
    pack: {variant: dual-screen}
    systems:
      nintendo_ds: {emulator: watermelonds}
  - name: rp5
    match: {model: "Retroid Pocket 5"}
  - name: rp-nova
    match: {model: "Retroid Pocket Nova"}
  - name: pocket-dmg
    match: {model: "Pocket DMG"}
```

impl-00 Task 1 also added the Thor's part number to the `chipsets:` block in `defaults.yaml` above if it
was missing.

- [x] **Step 2: Write the failing tests**

`tests/test_builtin_data.py`:

```python
from reap.config.builtin import load_builtin, system_ids

SYSTEM_IDS = {
    "arcade_finalburnneo", "arcade_mame2003plus", "atari_2600", "atari_5200", "atari_7800",
    "atari_jaguar", "atari_lynx", "cbs_colecovision", "commodore_64", "microsoft_xbox",
    "microsoft_xbox_360", "nec_supergrafx", "nec_turbografx_16", "nec_turbografx_cd",
    "nintendo_3ds", "nintendo_64", "nintendo_ds", "nintendo_famicom_disk_system",
    "nintendo_game_boy_advance", "nintendo_game_boy_color", "nintendo_game_boy",
    "nintendo_gamecube", "nintendo_nes", "nintendo_pokemon_mini", "nintendo_snes",
    "nintendo_super_game_boy", "nintendo_switch", "nintendo_virtual_boy", "nintendo_wiiu",
    "nintendo_wii", "pico_8", "sega_32x", "sega_cd", "sega_dreamcast", "sega_game_gear",
    "sega_genesis", "sega_master_system", "sega_naomi", "sega_saturn", "sega_sg_1000",
    "snk_neo_geo", "snk_neo_geo_cd", "snk_neo_geo_pocket", "snk_neo_geo_pocket_color",
    "sony_playstation_2", "sony_playstation_3", "sony_playstation_portable",
    "sony_playstation_vita", "sony_playstation",
}


def test_systems_are_exactly_the_49_ids():
    builtin = load_builtin()
    assert len(SYSTEM_IDS) == 49
    assert system_ids(builtin) == SYSTEM_IDS


def test_every_system_starts_disabled():
    systems = load_builtin().defaults["systems"]
    assert [s for s, spec in systems.items() if spec["enabled"] is not False] == []


def test_33_systems_use_retroarch_and_16_standalone():
    systems = load_builtin().defaults["systems"]
    retroarch = [s for s, spec in systems.items() if spec["emulator"] == "retroarch"]
    assert (len(retroarch), len(systems) - len(retroarch)) == (33, 16)


def test_every_emulator_is_in_the_app_catalog_of_17():
    defaults = load_builtin().defaults
    assert len(defaults["apps"]) == 17
    missing = {spec["emulator"] for spec in defaults["systems"].values()} - set(defaults["apps"])
    assert missing == set()


def test_cores_are_exactly_the_24_the_systems_use():
    defaults = load_builtin().defaults
    used = {spec["core"] for spec in defaults["systems"].values() if spec["emulator"] == "retroarch"}
    assert len(used) == 24
    assert set(defaults["cores"]) == used


def test_standalone_systems_carry_no_core():
    systems = load_builtin().defaults["systems"]
    assert [s for s, spec in systems.items() if spec["emulator"] != "retroarch" and "core" in spec] == []


def test_only_mupen64plus_next_has_two_builds():
    cores = load_builtin().defaults["cores"]
    multi = {key: spec["builds"] for key, spec in cores.items() if len(spec["builds"]) > 1}
    assert multi == {
        "mupen64plus_next": [{"id": "mupen64plus_next_gles3", "min_gles": 3}, {"id": "mupen64plus_next_gles2"}]
    }


def test_chipset_part_numbers_are_unique():
    chipsets = load_builtin().defaults["chipsets"]
    parts = [p.upper() for spec in chipsets.values() for p in spec["soc_models"]]
    assert len(parts) == len(set(parts))


def test_one_profile_per_target_model():
    profiles = load_builtin().profiles
    assert sorted(p["name"] for p in profiles) == ["pocket-dmg", "rp-nova", "rp5", "thor"]


def test_thor_profile_settings():
    thor = next(p for p in load_builtin().profiles if p["name"] == "thor")
    assert thor["pack"] == {"variant": "dual-screen"}
    assert thor["systems"] == {"nintendo_ds": {"emulator": "watermelonds"}}
```

- [x] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest tests/test_builtin_data.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.config'`.

- [x] **Step 4: Write the loader**

`src/reap/config/__init__.py`: an empty file.

`src/reap/config/builtin.py`:

```python
"""The data reap ships with: waterfall tiers 1-3 (docs/topics/defaults.md)."""

from __future__ import annotations

from dataclasses import dataclass
from importlib import resources
from typing import Any

import yaml


@dataclass(frozen=True)
class Builtin:
    defaults: dict[str, Any]
    profiles: list[dict[str, Any]]


def _read(name: str) -> Any:
    text = (resources.files("reap") / "data" / name).read_text(encoding="utf-8")
    return yaml.safe_load(text)


def load_builtin() -> Builtin:
    return Builtin(defaults=_read("defaults.yaml"), profiles=_read("profiles.yaml")["profiles"])


def system_ids(builtin: Builtin) -> set[str]:
    return set(builtin.defaults["systems"])
```

- [x] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest tests/test_builtin_data.py -v`
Expected: 10 passed.

- [x] **Step 6: Point `docs/topics/defaults.md` at the data file**

Replace the paragraph "Until the code exists, this doc is the source of truth. After that, the data
files in the package are, and this doc points to them rather than repeating them." with:

```markdown
The source of truth is `src/reap/data/defaults.yaml` (systems, apps, cores, chipset families) and
`src/reap/data/profiles.yaml` (model profiles). The tables below describe that data; if they
disagree, the YAML wins. Fix the table.
```

- [x] **Step 7: Commit (only with authorization)**

```bash
git add src/reap/data src/reap/config tests/test_builtin_data.py docs/topics/defaults.md
git commit -m "feat: built-in systems, apps, cores, chipsets and profiles"
```

---

### Task 5: Merging layers, with the source of every value

**Files:**
- Create: `src/reap/config/merge.py`
- Create: `tests/test_merge.py`

**Interfaces:**
- Produces:
  - `reap.config.merge.Layer(tier: int, label: str, data: dict)`
  - `Merged(values: dict, sources: dict[tuple[str, ...], str])`
  - `merge_layers(layers: list[Layer]) -> Merged`

  `sources` maps each leaf path to the label of the layer that set it. A leaf is a scalar, a list, or
  an empty map.

- [x] **Step 1: Write the failing tests**

`tests/test_merge.py`:

```python
from reap.config.merge import Layer, merge_layers


def test_maps_merge_and_scalars_replace():
    merged = merge_layers(
        [
            Layer(1, "built-in defaults", {
                "systems": {"nintendo_ds": {"enabled": False, "emulator": "melonds"}},
                "pack": {"variant": "standard"},
            }),
            Layer(3, 'built-in model profile "thor"', {
                "systems": {"nintendo_ds": {"emulator": "watermelonds"}},
                "pack": {"variant": "dual-screen"},
            }),
            Layer(4, "config.yaml top level", {"systems": {"nintendo_ds": {"enabled": True}}}),
        ]
    )
    assert merged.values == {
        "systems": {"nintendo_ds": {"enabled": True, "emulator": "watermelonds"}},
        "pack": {"variant": "dual-screen"},
    }
    assert merged.sources[("systems", "nintendo_ds", "enabled")] == "config.yaml top level"
    assert merged.sources[("systems", "nintendo_ds", "emulator")] == 'built-in model profile "thor"'
    assert merged.sources[("pack", "variant")] == 'built-in model profile "thor"'


def test_lists_are_replaced_whole():
    merged = merge_layers(
        [
            Layer(1, "a", {"chipsets": {"f": {"soc_models": ["A", "B"]}}}),
            Layer(4, "b", {"chipsets": {"f": {"soc_models": ["C"]}}}),
        ]
    )
    assert merged.values["chipsets"]["f"]["soc_models"] == ["C"]
    assert merged.sources[("chipsets", "f", "soc_models")] == "b"


def test_a_map_replacing_a_scalar_drops_the_old_source():
    merged = merge_layers([Layer(1, "a", {"x": 1}), Layer(4, "b", {"x": {"y": 2}})])
    assert merged.values == {"x": {"y": 2}}
    assert merged.sources == {("x", "y"): "b"}


def test_inputs_are_not_mutated():
    base = {"pack": {"variant": "standard"}, "chipsets": {"f": {"soc_models": ["A"]}}}
    merge_layers([Layer(1, "a", base), Layer(4, "b", {"pack": {"variant": "dual-screen"}})])
    assert base == {"pack": {"variant": "standard"}, "chipsets": {"f": {"soc_models": ["A"]}}}
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_merge.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.config.merge'`.

- [x] **Step 3: Write the implementation**

`src/reap/config/merge.py`:

```python
"""Deep-merges config layers and remembers which layer set each value (docs/topics/configuration.md#merging)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SourcePath = tuple[str, ...]


@dataclass(frozen=True)
class Layer:
    tier: int
    label: str
    data: dict[str, Any]


@dataclass
class Merged:
    values: dict[str, Any] = field(default_factory=dict)
    sources: dict[SourcePath, str] = field(default_factory=dict)


def merge_layers(layers: list[Layer]) -> Merged:
    merged = Merged()
    for layer in layers:
        _merge(merged.values, merged.sources, layer.data, (), layer.label)
    return merged


def _merge(target: dict, sources: dict, data: dict, prefix: SourcePath, label: str) -> None:
    for key, value in data.items():
        path = prefix + (key,)
        if isinstance(value, dict):
            if not isinstance(target.get(key), dict):
                _forget(sources, path)
                target[key] = {}
            if not value and not target[key]:
                sources[path] = label
            _merge(target[key], sources, value, path, label)
        else:
            _forget(sources, path)
            target[key] = list(value) if isinstance(value, list) else value
            sources[path] = label


def _forget(sources: dict, path: SourcePath) -> None:
    for existing in [p for p in sources if p[: len(path)] == path]:
        del sources[existing]
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_merge.py -v`
Expected: 4 passed.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/config/merge.py tests/test_merge.py
git commit -m "feat: layer merge with provenance"
```

---

### Task 6: Matching a device: chipset family, tier, match

**Files:**
- Create: `src/reap/config/match.py`
- Create: `tests/test_match.py`

**Interfaces:**
- Consumes: `DeviceFacts` (Task 3).
- Produces:
  - `reap.config.match.chipset_family(soc_model: str, chipsets: dict) -> str | None`
  - `match_tier(match: dict) -> str`, returning `"chipset"`, `"model"` or `"serial"`
  - `matches(match: dict, facts: DeviceFacts, family: str | None) -> bool`

- [x] **Step 1: Write the failing tests**

`tests/test_match.py`:

```python
from reap.config.match import chipset_family, match_tier, matches
from reap.device.facts import DeviceFacts

CHIPSETS = {
    "snapdragon_8_gen_2": {"description": "8 Gen 2", "soc_models": ["SM8550", "QCS8550", "SG8275"]},
    "snapdragon_865": {"description": "865", "soc_models": ["SM8250"]},
}


def facts(**overrides):
    values = dict(
        connection_id="T1", serial="S1", manufacturer="AYN", model="TestThor", codename="thor",
        soc_model="QCS8550", abis=("arm64-v8a",), sdk=34, gles_major=3,
    )
    values.update(overrides)
    return DeviceFacts(**values)


def test_family_lookup_ignores_case():
    assert chipset_family("qcs8550", CHIPSETS) == "snapdragon_8_gen_2"


def test_unknown_or_empty_soc_has_no_family():
    assert chipset_family("SM8650", CHIPSETS) is None
    assert chipset_family("", CHIPSETS) is None


def test_match_tier_is_the_most_specific_key():
    assert match_tier({"chipset": "snapdragon_8_gen_2"}) == "chipset"
    assert match_tier({"model": "TestThor"}) == "model"
    assert match_tier({"chipset": "snapdragon_8_gen_2", "model": "TestThor"}) == "model"
    assert match_tier({"model": "TestThor", "serial": "S1"}) == "serial"


def test_every_key_must_match():
    device = facts()
    assert matches({"model": "TestThor"}, device, "snapdragon_8_gen_2")
    assert matches({"model": "TestThor", "manufacturer": "AYN"}, device, "snapdragon_8_gen_2")
    assert not matches({"model": "TestThor", "manufacturer": "Retroid"}, device, "snapdragon_8_gen_2")
    assert matches({"model": "TestThor", "codename": "thor"}, device, "snapdragon_8_gen_2")
    assert not matches({"model": "TestThor", "codename": "other"}, device, "snapdragon_8_gen_2")
    assert matches({"chipset": "snapdragon_8_gen_2"}, device, "snapdragon_8_gen_2")
    assert not matches({"chipset": "snapdragon_8_gen_2"}, device, None)


def test_numeric_match_values_match():
    assert matches({"serial": 12345678}, facts(serial="12345678"), None)
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_match.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.config.match'`.

- [x] **Step 3: Write the implementation**

`src/reap/config/match.py`:

```python
"""Which tiers apply to a device (docs/topics/configuration.md#matching-a-device)."""

from __future__ import annotations

from reap.device.facts import DeviceFacts


def chipset_family(soc_model: str, chipsets: dict) -> str | None:
    wanted = soc_model.strip().upper()
    if not wanted:
        return None
    for family, spec in chipsets.items():
        if wanted in {part.upper() for part in spec.get("soc_models", [])}:
            return family
    return None


def match_tier(match: dict) -> str:
    if "serial" in match:
        return "serial"
    if "model" in match:
        return "model"
    return "chipset"


def matches(match: dict, facts: DeviceFacts, family: str | None) -> bool:
    actual = {
        "chipset": family,
        "model": facts.model,
        "manufacturer": facts.manufacturer,
        "codename": facts.codename,
        "serial": facts.serial,
    }
    return all(actual.get(key) == str(value) for key, value in match.items())
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_match.py -v`
Expected: 5 passed.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/config/match.py tests/test_match.py
git commit -m "feat: chipset families and device matching"
```

---

### Task 7: Validation, and loading the user config

**Files:**
- Create: `src/reap/config/validate.py`
- Create: `src/reap/config/user.py`
- Modify: `src/reap/config/builtin.py` (validate on load)
- Create: `tests/test_validate.py`

**Interfaces:**
- Consumes: `ConfigError`, `Builtin`, `system_ids`.
- Produces:
  - in `reap.config.validate`:
    - `validate_layer(data, where, *, user: bool, system_ids: set[str] | None) -> None`, raising `ConfigError` with every problem listed
    - `validate_resolved(values, where) -> None`
    - `check_chipsets(chipsets) -> None`
    - `is_package_name(value: str) -> bool`
    - `VARIANTS = ("standard", "dual-screen")`
  - `reap.config.user.load_user(path: Path, system_ids: set[str]) -> dict`

- [x] **Step 1: Write the failing tests**

`tests/test_validate.py`:

```python
import pytest

from reap.config.user import load_user
from reap.config.validate import check_chipsets, is_package_name, validate_layer, validate_resolved
from reap.errors import ConfigError

IDS = {"nintendo_snes", "nintendo_ds"}


def problems(data, **kwargs):
    with pytest.raises(ConfigError) as info:
        validate_layer(data, "config.yaml", user=True, system_ids=IDS, **kwargs)
    return str(info.value)


def test_a_valid_user_layer_passes():
    validate_layer(
        {
            "pack": {"version": "latest", "variant": "dual-screen"},
            "systems": {"nintendo_snes": {"enabled": True}},
            "apps": {"moonlight": {"pack_id": "com.limelight", "install": True}},
            "profiles": [{"name": "thor", "match": {"model": "TestThor"}, "systems": {"nintendo_ds": {"enabled": True}}}],
        },
        "config.yaml",
        user=True,
        system_ids=IDS,
    )


def test_unknown_keys_suggest_the_closest():
    message = problems({"systems": {"nintendo_snes": {"emulater": "retroarch"}}})
    assert "unknown key `emulater` (did you mean `emulator`?)" in message


def test_unknown_system_suggests_the_closest():
    assert "did you mean `nintendo_snes`?" in problems({"systems": {"nintendo_snez": {"enabled": True}}})


def test_every_problem_is_listed_at_once():
    message = problems({"pack": {"variant": "triple"}, "updates": {"apps": "yes"}})
    assert "pack.variant" in message and "updates.apps" in message


def test_user_config_may_not_define_a_source():
    assert "extra-apks/" in problems({"apps": {"x": {"source": {"url": "https://example.org"}}}})


def test_profiles_need_a_name_and_a_match_and_may_not_hold_chipsets():
    message = problems({"profiles": [{"match": {}}, {"name": "a", "match": {"model": "M"}, "chipsets": {}}]})
    assert "needs a `name`" in message
    assert "needs at least one of" in message
    assert "unknown key `chipsets`" in message


def test_manufacturer_only_narrows_a_model():
    assert "only narrow a `model` match" in problems({"profiles": [{"name": "a", "match": {"manufacturer": "AYN"}}]})
    assert "only narrow a `model` match" in problems({"profiles": [{"name": "b", "match": {"codename": "thor"}}]})


def test_duplicate_profile_names_are_an_error():
    profiles = [{"name": "a", "match": {"model": "M"}}, {"name": "a", "match": {"model": "N"}}]
    assert "duplicate name `a`" in problems({"profiles": profiles})


def test_resolved_references_are_checked():
    values = {
        "systems": {
            "nintendo_snes": {"enabled": True, "emulator": "retroarch", "core": "snes9z"},
            "nintendo_ds": {"enabled": False, "emulator": "melonsd"},
        },
        "apps": {"retroarch": {"pack_id": "487343354", "package": "com.retroarch.aarch64"}, "melonds": {"pack_id": "me.magnum.melonds"}},
        "cores": {"snes9x": {"builds": [{"id": "snes9x"}]}},
    }
    with pytest.raises(ConfigError) as info:
        validate_resolved(values, "config for S1")
    assert "`snes9z` is not a core (did you mean `snes9x`?)" in str(info.value)
    assert "`melonsd` is not an app (did you mean `melonds`?)" in str(info.value)


def test_an_app_whose_pack_id_is_not_a_package_needs_package():
    values = {"systems": {}, "apps": {"retroarch": {"pack_id": "487343354"}}, "cores": {}}
    with pytest.raises(ConfigError, match="`package` is required"):
        validate_resolved(values, "config for S1")


def test_package_names():
    assert is_package_name("com.izzy2lost.x1box")
    assert is_package_name("org.azahar_emu.azahar")
    assert not is_package_name("487343354")
    assert not is_package_name("retroarch")


def test_a_part_number_in_two_families_is_an_error():
    with pytest.raises(ConfigError, match="SM8550"):
        check_chipsets({"a": {"soc_models": ["SM8550"]}, "b": {"soc_models": ["sm8550"]}})


def test_empty_and_missing_user_config_mean_no_settings(tmp_path):
    assert load_user(tmp_path / "config.yaml", IDS) == {}
    (tmp_path / "config.yaml").write_text("", encoding="utf-8")
    assert load_user(tmp_path / "config.yaml", IDS) == {}


def test_user_config_that_is_not_a_map_is_an_error(tmp_path):
    (tmp_path / "config.yaml").write_text("- just\n- a list\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="top level"):
        load_user(tmp_path / "config.yaml", IDS)
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_validate.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.config.user'`.

- [x] **Step 3: Write the implementation**

`src/reap/config/validate.py`:

```python
"""Checks on config layers and resolved configs (docs/topics/configuration.md#validation)."""

from __future__ import annotations

import difflib
import re
from typing import Any, Iterable

from reap.errors import ConfigError

TOP_KEYS = ("pack", "chipsets", "systems", "apps", "cores", "extra_apks", "obtainium", "updates", "profiles")
PROFILE_TOP_KEYS = tuple(k for k in TOP_KEYS if k not in ("chipsets", "profiles"))
SECTION_KEYS = {
    "pack": ("version", "variant"),
    "extra_apks": ("dir",),
    "obtainium": ("install", "import"),
    "updates": ("apps", "cores"),
}
ENTRY_KEYS = {
    "chipsets": ("description", "soc_models"),
    "systems": ("enabled", "emulator", "core"),
    "apps": ("pack_id", "package", "source", "install", "hold"),
    "cores": ("builds",),
}
BUILD_KEYS = ("id", "min_gles")
MATCH_KEYS = ("chipset", "model", "manufacturer", "codename", "serial")
VARIANTS = ("standard", "dual-screen")
BOOL_KEYS = {"install", "import", "apps", "cores", "enabled", "hold"}
_PACKAGE_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+$")


def is_package_name(value: str) -> bool:
    return bool(_PACKAGE_NAME.match(value))


def _hint(word: str, choices: Iterable[str]) -> str:
    close = difflib.get_close_matches(str(word), list(choices), n=1, cutoff=0.6)
    return f" (did you mean `{close[0]}`?)" if close else ""


class _Problems:
    def __init__(self, where: str):
        self.where = where
        self.items: list[str] = []

    def unknown(self, path: str, key: str, allowed: Iterable[str]) -> None:
        self.items.append(f"{path}: unknown key `{key}`{_hint(key, allowed)}")

    def add(self, message: str) -> None:
        self.items.append(message)

    def raise_if_any(self) -> None:
        if self.items:
            raise ConfigError(f"{self.where}:\n  " + "\n  ".join(self.items))


def validate_layer(data: Any, where: str, *, user: bool, system_ids: set[str] | None) -> None:
    problems = _Problems(where)
    _check_layer(data, "", problems, user=user, system_ids=system_ids, top=True)
    problems.raise_if_any()


def _check_layer(data, prefix, problems, *, user, system_ids, top) -> None:
    if not isinstance(data, dict):
        problems.add(f"{prefix or 'top level'}: expected a map")
        return
    allowed = TOP_KEYS if top else PROFILE_TOP_KEYS
    for key, value in data.items():
        path = f"{prefix}{key}"
        if key not in allowed:
            problems.unknown(prefix.rstrip(".") or "top level", key, allowed)
        elif key in SECTION_KEYS:
            _check_section(key, value, path, problems)
        elif key in ENTRY_KEYS:
            _check_entries(key, value, path, problems, user=user, system_ids=system_ids)
        else:
            _check_profiles(value, path, problems, user=user, system_ids=system_ids)


def _check_section(section, value, path, problems) -> None:
    if not isinstance(value, dict):
        problems.add(f"{path}: expected a map")
        return
    for key, val in value.items():
        if key not in SECTION_KEYS[section]:
            problems.unknown(path, key, SECTION_KEYS[section])
        elif key in BOOL_KEYS and not isinstance(val, bool):
            problems.add(f"{path}.{key}: expected true or false")
        elif section == "pack" and key == "variant" and val not in VARIANTS:
            problems.add(f"{path}.variant: expected one of {', '.join(VARIANTS)}")
        elif section in ("pack", "extra_apks") and not isinstance(val, str):
            problems.add(f"{path}.{key}: expected text")


def _check_entries(kind, value, path, problems, *, user, system_ids) -> None:
    if not isinstance(value, dict):
        problems.add(f"{path}: expected a map")
        return
    for name, entry in value.items():
        here = f"{path}.{name}"
        if kind == "systems" and system_ids is not None and name not in system_ids:
            problems.unknown(path, name, system_ids)
            continue
        if not isinstance(entry, dict):
            problems.add(f"{here}: expected a map")
            continue
        for key, val in entry.items():
            if key not in ENTRY_KEYS[kind]:
                problems.unknown(here, key, ENTRY_KEYS[kind])
            elif key in BOOL_KEYS and not isinstance(val, bool):
                problems.add(f"{here}.{key}: expected true or false")
            elif kind == "apps" and key == "source" and user:
                problems.add(f"{here}.source: only built-in data may define a source; put APKs from elsewhere in extra-apks/")
            elif kind == "chipsets" and key == "soc_models" and not (
                isinstance(val, list) and all(isinstance(part, str) for part in val)
            ):
                problems.add(f"{here}.soc_models: expected a list of part numbers")
            elif kind == "cores" and key == "builds":
                _check_builds(val, f"{here}.builds", problems)


def _check_builds(value, path, problems) -> None:
    if not isinstance(value, list) or not value:
        problems.add(f"{path}: expected a non-empty list")
        return
    for index, build in enumerate(value):
        here = f"{path}[{index}]"
        if not isinstance(build, dict) or not isinstance(build.get("id"), str):
            problems.add(f"{here}: needs an `id`")
            continue
        for key in build:
            if key not in BUILD_KEYS:
                problems.unknown(here, key, BUILD_KEYS)
        if "min_gles" in build and not isinstance(build["min_gles"], int):
            problems.add(f"{here}.min_gles: expected a whole number")


def _check_profiles(value, path, problems, *, user, system_ids) -> None:
    if not isinstance(value, list):
        problems.add(f"{path}: expected a list of profiles")
        return
    names: set[str] = set()
    for index, profile in enumerate(value):
        here = f"{path}[{index}]"
        if not isinstance(profile, dict):
            problems.add(f"{here}: expected a map")
            continue
        name = profile.get("name")
        if not isinstance(name, str) or not name:
            problems.add(f"{here}: needs a `name`")
        elif name in names:
            problems.add(f"{here}: duplicate name `{name}`")
        else:
            names.add(name)
        _check_match(profile.get("match"), f"{here}.match", problems)
        overrides = {k: v for k, v in profile.items() if k not in ("name", "match")}
        _check_layer(overrides, f"{here}.", problems, user=user, system_ids=system_ids, top=False)


def _check_match(match, path, problems) -> None:
    if not isinstance(match, dict) or not match:
        problems.add(f"{path}: needs at least one of {', '.join(MATCH_KEYS)}")
        return
    for key, value in match.items():
        if key not in MATCH_KEYS:
            problems.unknown(path, key, MATCH_KEYS)
        elif isinstance(value, bool) or not isinstance(value, (str, int)):
            problems.add(f"{path}.{key}: expected text")
    if ({"manufacturer", "codename"} & match.keys()) and "model" not in match:
        problems.add(f"{path}: `manufacturer` and `codename` only narrow a `model` match")


def check_chipsets(chipsets: dict) -> None:
    problems = _Problems("chipsets")
    owners: dict[str, str] = {}
    for family, spec in chipsets.items():
        for part in spec.get("soc_models", []):
            key = part.upper()
            if key in owners and owners[key] != family:
                problems.add(f"{key} is listed in both `{owners[key]}` and `{family}`")
            owners.setdefault(key, family)
    problems.raise_if_any()


def validate_resolved(values: dict, where: str) -> None:
    problems = _Problems(where)
    apps = values.get("apps", {})
    cores = values.get("cores", {})
    for system, spec in values.get("systems", {}).items():
        emulator = spec.get("emulator")
        if emulator not in apps:
            problems.add(f"systems.{system}.emulator: `{emulator}` is not an app{_hint(emulator, apps)}")
        elif emulator == "retroarch":
            core = spec.get("core")
            if not core:
                problems.add(f"systems.{system}: RetroArch needs a `core`")
            elif core not in cores:
                problems.add(f"systems.{system}.core: `{core}` is not a core{_hint(core, cores)}")
    for key, spec in apps.items():
        if "pack_id" not in spec and "source" not in spec:
            problems.add(f"apps.{key}: needs a `pack_id`")
        elif "package" not in spec and not is_package_name(str(spec.get("pack_id", ""))):
            problems.add(f"apps.{key}: `pack_id` {spec.get('pack_id')!r} is not a package name, so `package` is required")
    problems.raise_if_any()
```

`src/reap/config/user.py`:

```python
"""Reads the user's config.yaml (docs/topics/configuration.md)."""

from __future__ import annotations

from pathlib import Path

import yaml

from reap.config.validate import validate_layer
from reap.errors import ConfigError


def load_user(path: Path, system_ids: set[str]) -> dict:
    if not path.exists():
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path}: not valid YAML: {exc}") from exc
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: the top level must be a map of settings")
    validate_layer(data, str(path), user=True, system_ids=system_ids)
    return data
```

Modify `src/reap/config/builtin.py` so that `load_builtin` validates the data:

```python
def load_builtin() -> Builtin:
    from reap.config.validate import validate_layer

    defaults = _read("defaults.yaml")
    profiles = _read("profiles.yaml")["profiles"]
    validate_layer(defaults, "built-in defaults.yaml", user=False, system_ids=None)
    validate_layer({"profiles": profiles}, "built-in profiles.yaml", user=False, system_ids=set(defaults["systems"]))
    return Builtin(defaults=defaults, profiles=profiles)
```

The import sits inside the function because `validate.py` doesn't import `builtin.py`, so there is no
cycle. The local import just keeps the module's top level light.

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_validate.py tests/test_builtin_data.py -v`
Expected: all passed. The built-in data now passes validation as well.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/config tests/test_validate.py
git commit -m "feat: config validation and user config loading"
```

---

### Task 8: Resolving one device's config through the seven tiers

**Files:**
- Create: `src/reap/config/resolve.py`
- Create: `tests/test_resolve.py`

**Interfaces:**
- Consumes: `Builtin` (Task 4); `Layer` and `merge_layers` (Task 5); `chipset_family`, `match_tier` and `matches` (Task 6); `check_chipsets` and `validate_resolved` (Task 7).
- Produces:
  - `reap.config.resolve.Resolved(values: dict, sources: dict[tuple[str, ...], str], family: str | None, layers: tuple[str, ...])`
  - `merged_chipsets(builtin, user) -> dict`
  - `resolve(builtin, user, facts) -> Resolved`

- [x] **Step 1: Write the failing tests**

`tests/test_resolve.py`:

```python
import pytest

from reap.config.builtin import Builtin
from reap.config.resolve import resolve
from reap.device.facts import DeviceFacts
from reap.errors import ConfigError


def app(key):
    return {"pack_id": f"org.example.{key}", "install": False, "hold": False}


BUILTIN = Builtin(
    defaults={
        "pack": {"version": "latest", "variant": "standard"},
        "chipsets": {"snapdragon_8_gen_2": {"description": "8 Gen 2", "soc_models": ["SM8550", "QCS8550"]}},
        "systems": {
            "nintendo_ds": {"enabled": False, "emulator": "melonds"},
            "nintendo_switch": {"enabled": False, "emulator": "eden"},
            "nintendo_3ds": {"enabled": False, "emulator": "azahar"},
            "nintendo_snes": {"enabled": False, "emulator": "retroarch", "core": "snes9x"},
        },
        "apps": {
            **{key: app(key) for key in ("melonds", "watermelonds", "eden", "azahar")},
            "retroarch": {"pack_id": "487343354", "package": "com.retroarch.aarch64", "install": False, "hold": False},
        },
        "cores": {"snes9x": {"builds": [{"id": "snes9x"}]}},
    },
    profiles=[
        {"name": "thor", "match": {"model": "TestThor"}, "pack": {"variant": "dual-screen"},
         "systems": {"nintendo_ds": {"emulator": "watermelonds"}}},
    ],
)


def thor(**overrides):
    values = dict(connection_id="T1", serial="SERIAL1", manufacturer="AYN", model="TestThor", codename="thor",
                  soc_model="SM8550", abis=("arm64-v8a",), sdk=34, gles_major=3)
    values.update(overrides)
    return DeviceFacts(**values)


def test_the_worked_thor_example():
    user = {
        "systems": {"nintendo_ds": {"enabled": True}},
        "profiles": [
            {"name": "sd8g2", "match": {"chipset": "snapdragon_8_gen_2"}, "systems": {"nintendo_switch": {"enabled": True}}},
            {"name": "thor", "match": {"model": "TestThor"}, "systems": {"nintendo_3ds": {"enabled": True}}},
            {"name": "my-thor", "match": {"serial": "SERIAL1"}, "apps": {"eden": {"hold": True}}},
        ],
    }
    resolved = resolve(BUILTIN, user, thor())
    v, s = resolved.values, resolved.sources
    assert resolved.family == "snapdragon_8_gen_2"
    assert v["pack"]["variant"] == "dual-screen"
    assert s[("pack", "variant")] == 'built-in model profile "thor"'
    assert v["systems"]["nintendo_ds"] == {"enabled": True, "emulator": "watermelonds"}
    assert s[("systems", "nintendo_ds", "enabled")] == "config.yaml top level"
    assert s[("systems", "nintendo_switch", "enabled")] == 'config.yaml profile "sd8g2" (chipset)'
    assert s[("systems", "nintendo_3ds", "enabled")] == 'config.yaml profile "thor" (model)'
    assert v["apps"]["eden"]["hold"] is True
    assert s[("apps", "eden", "hold")] == 'config.yaml profile "my-thor" (serial)'


def test_user_top_level_beats_the_builtin_model_profile():
    resolved = resolve(BUILTIN, {"pack": {"variant": "standard"}}, thor())
    assert resolved.values["pack"]["variant"] == "standard"
    assert resolved.sources[("pack", "variant")] == "config.yaml top level"


def test_serial_beats_model_beats_chipset_regardless_of_file_order():
    user = {"profiles": [
        {"name": "s", "match": {"serial": "SERIAL1"}, "pack": {"version": "v3"}},
        {"name": "m", "match": {"model": "TestThor"}, "pack": {"version": "v2"}},
        {"name": "c", "match": {"chipset": "snapdragon_8_gen_2"}, "pack": {"version": "v1"}},
    ]}
    assert resolve(BUILTIN, user, thor()).values["pack"]["version"] == "v3"


def test_profiles_at_the_same_tier_apply_in_file_order():
    user = {"profiles": [
        {"name": "first", "match": {"model": "TestThor"}, "pack": {"version": "v1"}},
        {"name": "second", "match": {"model": "TestThor"}, "pack": {"version": "v2"}},
    ]}
    assert resolve(BUILTIN, user, thor()).values["pack"]["version"] == "v2"


def test_two_matching_builtin_model_profiles_is_an_error():
    twice = Builtin(BUILTIN.defaults, BUILTIN.profiles + [{"name": "thor2", "match": {"model": "TestThor"}}])
    with pytest.raises(ConfigError, match="thor, thor2"):
        resolve(twice, {}, thor())


def test_a_user_part_number_joins_a_family():
    user = {
        "chipsets": {"snapdragon_8_gen_2": {"soc_models": ["SM8550", "QCS8550", "SG8275"]}},
        "profiles": [{"name": "c", "match": {"chipset": "snapdragon_8_gen_2"}, "pack": {"version": "v9"}}],
    }
    resolved = resolve(BUILTIN, user, thor(soc_model="SG8275", model="PocketDMG"))
    assert resolved.family == "snapdragon_8_gen_2"
    assert resolved.values["pack"]["version"] == "v9"


def test_an_unlisted_soc_gets_no_chipset_tier():
    user = {"profiles": [{"name": "c", "match": {"chipset": "snapdragon_8_gen_2"}, "pack": {"version": "v9"}}]}
    resolved = resolve(BUILTIN, user, thor(soc_model="SM8650"))
    assert resolved.family is None
    assert resolved.values["pack"]["version"] == "latest"


def test_core_is_ignored_when_emulator_is_not_retroarch():
    resolved = resolve(BUILTIN, {"systems": {"nintendo_snes": {"emulator": "eden"}}}, thor())
    assert resolved.values["systems"]["nintendo_snes"] == {"enabled": False, "emulator": "eden", "core": "snes9x"}


def test_a_bad_reference_is_reported_for_the_device():
    with pytest.raises(ConfigError, match="config for SERIAL1"):
        resolve(BUILTIN, {"systems": {"nintendo_ds": {"emulator": "melonsd"}}}, thor())
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_resolve.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.config.resolve'`.

- [x] **Step 3: Write the implementation**

`src/reap/config/resolve.py`:

```python
"""Builds one device's config from the seven tiers (docs/topics/configuration.md#the-waterfall)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from reap.config.builtin import Builtin
from reap.config.match import chipset_family, match_tier, matches
from reap.config.merge import Layer, merge_layers
from reap.config.validate import check_chipsets, validate_resolved
from reap.device.facts import DeviceFacts
from reap.errors import ConfigError

_TIERS = {
    ("built-in", "chipset"): 2,
    ("built-in", "model"): 3,
    ("user", "chipset"): 5,
    ("user", "model"): 6,
    ("user", "serial"): 7,
}


@dataclass(frozen=True)
class Resolved:
    values: dict[str, Any]
    sources: dict[tuple[str, ...], str]
    family: str | None
    layers: tuple[str, ...]


def merged_chipsets(builtin: Builtin, user: dict) -> dict:
    """The chipsets table from tiers 1 and 4 only, so no profile can change its own match."""
    chipsets = merge_layers(
        [
            Layer(1, "built-in defaults", {"chipsets": builtin.defaults.get("chipsets", {})}),
            Layer(4, "config.yaml top level", {"chipsets": user.get("chipsets", {})}),
        ]
    ).values.get("chipsets", {})
    check_chipsets(chipsets)
    return chipsets


def _overrides(entry: dict) -> dict:
    return {key: value for key, value in entry.items() if key not in ("name", "match")}


def resolve(builtin: Builtin, user: dict, facts: DeviceFacts) -> Resolved:
    family = chipset_family(facts.soc_model, merged_chipsets(builtin, user))
    layers = [Layer(1, "built-in defaults", builtin.defaults)]

    profiles = [p for p in builtin.profiles if matches(p["match"], facts, family)]
    models = [p for p in profiles if match_tier(p["match"]) == "model"]
    if len(models) > 1:
        names = ", ".join(p["name"] for p in models)
        raise ConfigError(f"{facts.serial}: built-in model profiles {names} all match; the built-in data is wrong")
    for tier in ("chipset", "model"):
        for profile in (p for p in profiles if match_tier(p["match"]) == tier):
            label = f'built-in {tier} profile "{profile["name"]}"'
            layers.append(Layer(_TIERS[("built-in", tier)], label, _overrides(profile)))

    layers.append(Layer(4, "config.yaml top level", {k: v for k, v in user.items() if k != "profiles"}))

    yours = [p for p in user.get("profiles", []) if matches(p["match"], facts, family)]
    for tier in ("chipset", "model", "serial"):
        for profile in (p for p in yours if match_tier(p["match"]) == tier):
            label = f'config.yaml profile "{profile["name"]}" ({tier})'
            layers.append(Layer(_TIERS[("user", tier)], label, _overrides(profile)))

    merged = merge_layers(layers)
    validate_resolved(merged.values, f"config for {facts.serial}")
    return Resolved(merged.values, merged.sources, family, tuple(layer.label for layer in layers))
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_resolve.py -v`
Expected: 9 passed.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/config/resolve.py tests/test_resolve.py
git commit -m "feat: seven-tier config resolution"
```

---

### Task 9: Choosing devices, and `reap devices`

**Files:**
- Create: `src/reap/commands/__init__.py` (empty)
- Create: `src/reap/commands/common.py`
- Create: `src/reap/commands/devices.py`
- Modify: `src/reap/cli.py` (register `devices`)
- Create: `tests/test_devices_command.py`

**Interfaces:**
- Consumes: `Context`; `read_facts`; `load_builtin` and `system_ids`; `load_user`; `merged_chipsets`; `chipset_family`, `match_tier` and `matches`.
- Produces:
  - `reap.commands.common.Connected(device: DeviceLike, facts: DeviceFacts)`: a connected device that is ready to use
  - `load_configs(ctx) -> tuple[Builtin, dict]`
  - `connected(ctx) -> tuple[list[Connected], list[AdbEntry]]`
  - `select(ctx, builtin, user, device_arg: str | None, all_devices: bool) -> list[Connected]`. `device_arg` is a serial, an ADB connection id, or the name of one of the user's profiles that matches by serial (`docs/topics/cli.md#choosing-a-device`).
  - `add_device_options(parser, allow_all: bool) -> None`, which adds `-d/--device` and optionally `--all`
  - `STATE_HINTS: dict[str, str]`

- [x] **Step 1: Write the failing tests**

`tests/test_devices_command.py`:

```python
import io

import pytest

from reap import cli
from reap.commands.common import load_configs, select
from reap.context import Context
from reap.errors import DeviceError
from reap.workspace import Workspace
from tests.fakes import FakeAdb, FakeDevice, device_props


def ctx_for(tmp_path, adb):
    return Context(Workspace(tmp_path), adb, io.StringIO(), io.StringIO())


def two_devices():
    return FakeAdb([
        FakeDevice("T1", props=device_props(**{"ro.serialno": "S1"})),
        FakeDevice("T2", props=device_props(**{"ro.serialno": "S2", "ro.product.model": "Other"})),
    ])


def test_select_refuses_to_guess_between_devices(tmp_path):
    ctx = ctx_for(tmp_path, two_devices())
    builtin, user = load_configs(ctx)
    with pytest.raises(DeviceError, match="S1, S2"):
        select(ctx, builtin, user, None, False)


def test_select_by_serial_connection_id_or_serial_profile_name(tmp_path):
    (tmp_path / "config.yaml").write_text(
        "profiles:\n  - name: other\n    match: {serial: S2}\n", encoding="utf-8"
    )
    ctx = ctx_for(tmp_path, two_devices())
    builtin, user = load_configs(ctx)
    assert [c.facts.serial for c in select(ctx, builtin, user, "S1", False)] == ["S1"]
    assert [c.facts.serial for c in select(ctx, builtin, user, "T2", False)] == ["S2"]
    assert [c.facts.serial for c in select(ctx, builtin, user, "other", False)] == ["S2"]
    assert [c.facts.serial for c in select(ctx, builtin, user, None, True)] == ["S1", "S2"]


def test_select_refuses_a_profile_that_can_cover_several_devices(tmp_path):
    (tmp_path / "config.yaml").write_text(
        "profiles:\n  - name: others\n    match: {model: Other}\n", encoding="utf-8"
    )
    ctx = ctx_for(tmp_path, two_devices())
    builtin, user = load_configs(ctx)
    with pytest.raises(DeviceError, match="matches by model"):
        select(ctx, builtin, user, "others", False)


def test_select_with_no_usable_device_explains_why(tmp_path):
    adb = FakeAdb([FakeDevice("T1")], states={"T1": "unauthorized"})
    ctx = ctx_for(tmp_path, adb)
    builtin, user = load_configs(ctx)
    with pytest.raises(DeviceError, match="T1 is unauthorized"):
        select(ctx, builtin, user, None, False)


def test_devices_command_lists_facts_and_matches(tmp_path):
    (tmp_path / "config.yaml").write_text(
        "profiles:\n  - name: mine\n    match: {serial: S1}\n", encoding="utf-8"
    )
    adb = FakeAdb([FakeDevice("T1", props=device_props(**{"ro.serialno": "S1"}))])
    out = io.StringIO()
    assert cli.main(["--workspace", str(tmp_path), "devices"], adb=adb, out=out) == 0
    text = out.getvalue()
    assert "S1  (T1)" in text
    assert "SM8550 -> snapdragon_8_gen_2" in text
    assert "codename thor" in text
    assert "profiles   built-in: none; config.yaml: mine" in text


def test_devices_lists_unknown_family(tmp_path):
    adb = FakeAdb([FakeDevice("T1", props=device_props(**{"ro.soc.model": ""}))])
    out = io.StringIO()
    cli.main(["--workspace", str(tmp_path), "devices"], adb=adb, out=out)
    assert "(empty ro.soc.model) -> no family" in out.getvalue()


def test_devices_command_shows_unauthorized_with_a_hint(tmp_path):
    adb = FakeAdb([FakeDevice("T1")], states={"T1": "unauthorized"})
    out = io.StringIO()
    assert cli.main(["--workspace", str(tmp_path), "devices"], adb=adb, out=out) == 0
    assert "T1  unauthorized: accept the USB debugging prompt on the device" in out.getvalue()
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_devices_command.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.commands'`.

- [x] **Step 3: Write the implementation**

`src/reap/commands/__init__.py`: an empty file.

`src/reap/commands/common.py`:

```python
"""Shared by commands: loading both configs and choosing devices (docs/topics/cli.md#choosing-a-device)."""

from __future__ import annotations

import argparse
from dataclasses import dataclass

from reap.config.builtin import Builtin, load_builtin, system_ids
from reap.config.match import chipset_family, match_tier, matches
from reap.config.resolve import merged_chipsets
from reap.config.user import load_user
from reap.context import Context
from reap.device.adb import AdbEntry, DeviceLike
from reap.device.facts import DeviceFacts, read_facts
from reap.errors import DeviceError

STATE_HINTS = {
    "unauthorized": "accept the USB debugging prompt on the device",
    "offline": "reconnect the device, or restart adb with `adb kill-server`",
    "no permissions": "on Linux, add a udev rule for the device",
}


@dataclass(frozen=True)
class Connected:
    """A connected device that is ready to use, and what reap read from it."""

    device: DeviceLike
    facts: DeviceFacts


def load_configs(ctx: Context) -> tuple[Builtin, dict]:
    builtin = load_builtin()
    return builtin, load_user(ctx.workspace.config_path, system_ids(builtin))


def connected(ctx: Context) -> tuple[list[Connected], list[AdbEntry]]:
    ready: list[Connected] = []
    unusable: list[AdbEntry] = []
    for entry in ctx.adb.devices():
        if entry.state == "device":
            device = ctx.adb.device(entry.connection_id)
            ready.append(Connected(device, read_facts(device)))
        else:
            unusable.append(entry)
    return ready, unusable


def add_device_options(parser: argparse.ArgumentParser, allow_all: bool) -> None:
    parser.add_argument("-d", "--device", help="serial, ADB connection id, or the name of a profile that matches by serial")
    if allow_all:
        parser.add_argument("--all", action="store_true", help="every connected device, one after another")


def _by_profile_name(builtin: Builtin, user: dict, ready: list[Connected], name: str) -> list[Connected]:
    """`-d <name>`: the connected device that one of the user's serial profiles matches."""
    profile = next((p for p in user.get("profiles", []) if p.get("name") == name), None)
    if profile is None:
        return []
    tier = match_tier(profile["match"])
    if tier != "serial":
        raise DeviceError(
            f"profile `{name}` matches by {tier}, so it can cover several devices; "
            "give -d a serial, or the name of a profile that matches by serial"
        )
    chipsets = merged_chipsets(builtin, user)
    return [c for c in ready if matches(profile["match"], c.facts, chipset_family(c.facts.soc_model, chipsets))]


def select(ctx: Context, builtin: Builtin, user: dict, device_arg: str | None, all_devices: bool) -> list[Connected]:
    ready, unusable = connected(ctx)
    if not ready:
        why = "; ".join(f"{e.connection_id} is {e.state}" for e in unusable)
        raise DeviceError("no usable device connected" + (f" ({why})" if why else ""))
    if all_devices:
        return ready
    if device_arg:
        hits = [c for c in ready if device_arg in (c.facts.serial, c.facts.connection_id)]
        if not hits:
            hits = _by_profile_name(builtin, user, ready, device_arg)
        if len(hits) == 1:
            return hits
        if not hits:
            raise DeviceError(f"no connected device matches `{device_arg}`")
        serials = ", ".join(c.facts.serial for c in hits)
        raise DeviceError(f"`{device_arg}` matches {len(hits)} connected devices; use a serial: {serials}")
    if len(ready) == 1:
        return ready
    serials = ", ".join(c.facts.serial for c in ready)
    raise DeviceError(f"several devices are connected; pick one with -d or use --all: {serials}")
```

`src/reap/commands/devices.py`:

```python
"""`reap devices` (docs/topics/cli.md#commands)."""

from __future__ import annotations

from reap.commands.common import STATE_HINTS, connected, load_configs
from reap.config.match import chipset_family, matches
from reap.config.resolve import merged_chipsets


def add_parser(sub) -> None:
    sub.add_parser("devices", help="list connected devices and the profiles that match them")


def run(ctx, args) -> int:
    builtin, user = load_configs(ctx)
    chipsets = merged_chipsets(builtin, user)
    ready, unusable = connected(ctx)
    for found in ready:
        f = found.facts
        family = chipset_family(f.soc_model, chipsets)
        builtins = [p["name"] for p in builtin.profiles if matches(p["match"], f, family)]
        yours = [p["name"] for p in user.get("profiles", []) if matches(p["match"], f, family)]
        print(f"{f.serial}  ({f.connection_id})", file=ctx.out)
        print(f"  model      {f.manufacturer} {f.model} (codename {f.codename})", file=ctx.out)
        print(f"  chipset    {f.soc_model or '(empty ro.soc.model)'} -> {family or 'no family'}", file=ctx.out)
        print(f"  android    SDK {f.sdk}, ABIs {', '.join(f.abis) or 'unknown'}", file=ctx.out)
        print(f"  profiles   built-in: {', '.join(builtins) or 'none'}; config.yaml: {', '.join(yours) or 'none'}", file=ctx.out)
    for entry in unusable:
        print(f"{entry.connection_id}  {entry.state}: {STATE_HINTS.get(entry.state, 'not usable')}", file=ctx.out)
    if not ready and not unusable:
        print("no devices connected", file=ctx.out)
    return 0
```

Modify `src/reap/cli.py`, replacing `commands()`:

```python
def commands() -> dict[str, tuple[AddParser, Run]]:
    """Every subcommand: name -> (adds its parser, runs it). Later tasks add entries here."""
    from reap.commands import devices

    return {"devices": (devices.add_parser, devices.run)}
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_devices_command.py tests/test_cli.py -v`
Expected: all passed.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/commands src/reap/cli.py tests/test_devices_command.py
git commit -m "feat: device selection and reap devices"
```

---

### Task 10: `reap config show`

**Files:**
- Create: `src/reap/config/show.py`
- Create: `src/reap/commands/config_show.py`
- Modify: `src/reap/cli.py` (register `config`)
- Create: `tests/test_config_show.py`

**Interfaces:**
- Consumes: `Resolved` and `resolve` (Task 8); `select`, `load_configs` and `add_device_options` (Task 9).
- Produces: `reap.config.show.render(resolved: Resolved) -> str`, one line per leaf: key, value, source, plus `(unused)` on an ignored `core`.

- [x] **Step 1: Write the failing tests**

`tests/test_config_show.py`:

```python
import io

from reap import cli
from reap.config.resolve import Resolved
from reap.config.show import render
from tests.fakes import FakeAdb, FakeDevice


def test_render_lines_name_the_source():
    resolved = Resolved(
        values={"pack": {"variant": "dual-screen"}, "chipsets": {"f": {"soc_models": ["A", "B"]}}},
        sources={("pack", "variant"): 'built-in model profile "thor"', ("chipsets", "f", "soc_models"): "built-in defaults"},
        family="f",
        layers=(),
    )
    lines = render(resolved).splitlines()
    assert lines[0].split() == ["chipsets.f.soc_models", "[A,", "B]", "built-in", "defaults"]
    assert lines[1].split() == ["pack.variant", "dual-screen", "built-in", "model", "profile", '"thor"']


def test_unused_core_is_marked():
    resolved = Resolved(
        values={"systems": {"nintendo_snes": {"emulator": "eden", "core": "snes9x"}}},
        sources={("systems", "nintendo_snes", "emulator"): "config.yaml top level",
                 ("systems", "nintendo_snes", "core"): "built-in defaults"},
        family=None,
        layers=(),
    )
    core_line = [line for line in render(resolved).splitlines() if ".core" in line][0]
    assert core_line.split()[1:3] == ["snes9x", "(unused)"]


def test_config_show_command_resolves_the_selected_device(tmp_path):
    (tmp_path / "config.yaml").write_text("systems:\n  nintendo_ds: {enabled: true}\n", encoding="utf-8")
    out = io.StringIO()
    code = cli.main(["--workspace", str(tmp_path), "config", "show"], adb=FakeAdb([FakeDevice()]), out=out)
    assert code == 0
    line = [l for l in out.getvalue().splitlines() if l.startswith("systems.nintendo_ds.enabled")][0]
    assert line.split() == ["systems.nintendo_ds.enabled", "true", "config.yaml", "top", "level"]
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_config_show.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.config.show'`.

- [x] **Step 3: Write the implementation**

`src/reap/config/show.py`:

```python
"""Text for `reap config show`: every value and the tier that set it (docs/topics/configuration.md)."""

from __future__ import annotations

from typing import Any, Iterator

from reap.config.resolve import Resolved


def _leaves(values: dict, prefix: tuple[str, ...] = ()) -> Iterator[tuple[tuple[str, ...], Any]]:
    for key in sorted(values):
        value = values[key]
        path = prefix + (key,)
        if isinstance(value, dict) and value:
            yield from _leaves(value, path)
        else:
            yield path, value


def _text(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return "[" + ", ".join(_text(item) for item in value) + "]"
    if isinstance(value, dict):
        return "{" + ", ".join(f"{k}: {_text(v)}" for k, v in value.items()) + "}"
    return str(value)


def _unused(path: tuple[str, ...], values: dict) -> bool:
    if len(path) == 3 and path[0] == "systems" and path[2] == "core":
        return values["systems"][path[1]].get("emulator") != "retroarch"
    return False


def render(resolved: Resolved) -> str:
    rows = []
    for path, value in _leaves(resolved.values):
        text = _text(value) + (" (unused)" if _unused(path, resolved.values) else "")
        rows.append((".".join(path), text, resolved.sources.get(path, "")))
    key_width = max((len(r[0]) for r in rows), default=0)
    value_width = max((len(r[1]) for r in rows), default=0)
    return "\n".join(f"{k:<{key_width}}  {v:<{value_width}}  {s}".rstrip() for k, v, s in rows)
```

`src/reap/commands/config_show.py`:

```python
"""`reap config show` (docs/topics/cli.md#commands)."""

from __future__ import annotations

from reap.commands.common import add_device_options, load_configs, select
from reap.config.resolve import resolve
from reap.config.show import render


def add_parser(sub) -> None:
    config = sub.add_parser("config", help="inspect the merged config")
    actions = config.add_subparsers(dest="config_command", required=True, metavar="ACTION")
    show = actions.add_parser("show", help="print a device's merged config and where each value came from")
    add_device_options(show, allow_all=False)


def run(ctx, args) -> int:
    builtin, user = load_configs(ctx)
    (chosen,) = select(ctx, builtin, user, args.device, False)
    resolved = resolve(builtin, user, chosen.facts)
    if resolved.family is None:
        print(
            f"warning: {chosen.facts.soc_model or 'empty ro.soc.model'} is in no chipset family; "
            "no chipset tier applies",
            file=ctx.err,
        )
    print(render(resolved), file=ctx.out)
    return 0
```

Modify `src/reap/cli.py`, replacing `commands()`:

```python
def commands() -> dict[str, tuple[AddParser, Run]]:
    """Every subcommand: name -> (adds its parser, runs it). Later tasks add entries here."""
    from reap.commands import config_show, devices

    return {
        "devices": (devices.add_parser, devices.run),
        "config": (config_show.add_parser, config_show.run),
    }
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_config_show.py -v`
Expected: 3 passed.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/config/show.py src/reap/commands/config_show.py src/reap/cli.py tests/test_config_show.py
git commit -m "feat: reap config show with provenance"
```

---

### Task 11: `reap doctor` (local checks)

**Files:**
- Create: `src/reap/commands/doctor.py`
- Modify: `src/reap/cli.py` (register `doctor`)
- Create: `tests/test_doctor.py`

**Interfaces:**
- Consumes: `connected`, `load_configs` and `STATE_HINTS` (Task 9); `ReapError`.
- Produces:
  - `reap.commands.doctor.Check(ok: bool, name: str, detail: str)`
  - `local_checks(ctx) -> list[Check]`
  - `run(ctx, args) -> int`, which returns 0 when every check is ok and 1 otherwise

  impl-02 adds network checks.

- [x] **Step 1: Write the failing tests**

`tests/test_doctor.py`:

```python
import io

from reap import cli
from tests.fakes import FakeAdb, FakeDevice


def run_doctor(tmp_path, adb):
    out = io.StringIO()
    code = cli.main(["--workspace", str(tmp_path), "doctor"], adb=adb, out=out)
    return code, out.getvalue()


def test_all_good(tmp_path):
    (tmp_path / "extra-apks").mkdir()
    code, text = run_doctor(tmp_path, FakeAdb([FakeDevice()]))
    assert code == 0
    assert "ok    adb: Android Debug Bridge version 1.0.41" in text
    assert "ok    devices: THOR0001" in text
    assert "ok    config: no config.yaml (nothing enabled)" in text


def test_missing_adb_fails(tmp_path):
    code, text = run_doctor(tmp_path, FakeAdb([], version=None))
    assert code == 1
    assert "FAIL  adb: not found on PATH; install Android platform-tools" in text


def test_unauthorized_device_fails_with_hint(tmp_path):
    code, text = run_doctor(tmp_path, FakeAdb([FakeDevice("T1")], states={"T1": "unauthorized"}))
    assert code == 1
    assert "FAIL  devices: T1 unauthorized (accept the USB debugging prompt on the device)" in text


def test_invalid_config_fails(tmp_path):
    (tmp_path / "config.yaml").write_text("pack: {variant: triple}\n", encoding="utf-8")
    code, text = run_doctor(tmp_path, FakeAdb([FakeDevice()]))
    assert code == 1
    assert "FAIL  config:" in text and "pack.variant" in text


def test_missing_extra_apks_is_only_a_note(tmp_path):
    code, text = run_doctor(tmp_path, FakeAdb([FakeDevice()]))
    assert code == 0
    assert "ok    extra-apks: no folder (no extra APKs)" in text
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_doctor.py -v`
Expected: FAIL. `doctor` is not a known command: `argparse` exits with code 2 and "invalid choice".

- [x] **Step 3: Write the implementation**

`src/reap/commands/doctor.py`:

```python
"""`reap doctor` (docs/topics/cli.md#commands). impl-02 adds the network checks."""

from __future__ import annotations

from dataclasses import dataclass

from reap.commands.common import STATE_HINTS, connected, load_configs
from reap.errors import ReapError


@dataclass(frozen=True)
class Check:
    ok: bool
    name: str
    detail: str


def add_parser(sub) -> None:
    sub.add_parser("doctor", help="check adb, devices, network and the workspace")


def local_checks(ctx) -> list[Check]:
    checks = []
    version = ctx.adb.version()
    checks.append(
        Check(True, "adb", version) if version
        else Check(False, "adb", "not found on PATH; install Android platform-tools")
    )
    if version:
        try:
            ready, unusable = connected(ctx)
        except ReapError as exc:
            checks.append(Check(False, "devices", str(exc)))
        else:
            for entry in unusable:
                hint = STATE_HINTS.get(entry.state, "not usable")
                checks.append(Check(False, "devices", f"{entry.connection_id} {entry.state} ({hint})"))
            if ready:
                checks.append(Check(True, "devices", ", ".join(t.facts.serial for t in ready)))
            elif not unusable:
                checks.append(Check(False, "devices", "none connected"))
    try:
        builtin, user = load_configs(ctx)
    except ReapError as exc:
        checks.append(Check(False, "config", str(exc)))
    else:
        if ctx.workspace.config_path.exists():
            enabled = sorted(s for s, spec in user.get("systems", {}).items() if spec.get("enabled"))
            checks.append(Check(True, "config", f"{ctx.workspace.config_path} ({len(enabled)} systems enabled at top level)"))
        else:
            checks.append(Check(True, "config", "no config.yaml (nothing enabled)"))
        folder = ctx.workspace.extra_apks_dir(builtin.defaults["extra_apks"]["dir"])
        if folder.is_dir():
            count = len(list(folder.glob("*.apk")))
            checks.append(Check(True, "extra-apks", f"{folder} ({count} APKs)"))
        else:
            checks.append(Check(True, "extra-apks", "no folder (no extra APKs)"))
    return checks


def run(ctx, args) -> int:
    checks = local_checks(ctx)
    for check in checks:
        print(f"{'ok  ' if check.ok else 'FAIL'}  {check.name}: {check.detail}", file=ctx.out)
    return 0 if all(check.ok for check in checks) else 1
```

Modify `src/reap/cli.py`, replacing `commands()`:

```python
def commands() -> dict[str, tuple[AddParser, Run]]:
    """Every subcommand: name -> (adds its parser, runs it). Later tasks add entries here."""
    from reap.commands import config_show, devices, doctor

    return {
        "devices": (devices.add_parser, devices.run),
        "config": (config_show.add_parser, config_show.run),
        "doctor": (doctor.add_parser, doctor.run),
    }
```

- [x] **Step 4: Run the whole suite**

Run: `uv run pytest -v`
Expected: every test passes.

- [x] **Step 5: Try it against a real device (manual, optional)**

With a device connected: `uv run reap devices`, `uv run reap config show`, `uv run reap doctor`.
Expected: the device's real facts, and a `config show` listing every system as disabled. If the device
is of one of the four target models, its built-in profile's name appears under `profiles` (proving the
model strings from impl-00 are right).

- [x] **Step 6: Commit (only with authorization)**

```bash
git add src/reap/commands/doctor.py src/reap/cli.py tests/test_doctor.py
git commit -m "feat: reap doctor local checks"
```

---

### Task 12: The architecture test

`docs/architecture.md#layers` says which units may import which. This test makes the table binding. It
fails when a package or top-level module under `src/reap/` is missing from the table, or when an import
points to the same layer or a higher one. Units in the table that don't exist yet are fine, because later
plans add them.

**Files:**
- Create: `tests/test_architecture.py`

**Interfaces:**
- Consumes: the layer table between `<!-- layers:begin -->` and `<!-- layers:end -->` in `docs/architecture.md`, and every `.py` file under `src/reap/`.
- Produces: `tests/test_architecture.py`. Later plans don't change it, because the table already lists their units. Every later "run the whole suite" step includes it.

- [x] **Step 1: Write the test**

`tests/test_architecture.py`:

```python
"""docs/architecture.md#layers, enforced: every unit is in the layer table, and imports point to lower layers."""

from __future__ import annotations

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "architecture.md"
SRC = ROOT / "src"
BEGIN, END = "<!-- layers:begin -->", "<!-- layers:end -->"


def table_rows() -> list[tuple[int, str]]:
    """(layer, unit) for every unit named in the table between the markers."""
    text = DOC.read_text(encoding="utf-8")
    if BEGIN not in text or END not in text:
        return []
    rows = []
    for line in text[text.index(BEGIN) + len(BEGIN) : text.index(END)].splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and cells[0].isdigit():
            rows += [(int(cells[0]), unit) for unit in re.findall(r"`([\w.]+)`", cells[1])]
    return rows


def modules() -> dict[str, Path]:
    """Every module under src/reap by dotted name. A package is its __init__.py."""
    found = {}
    for path in sorted((SRC / "reap").rglob("*.py")):
        parts = list(path.relative_to(SRC).with_suffix("").parts)
        if parts[-1] == "__init__":
            parts.pop()
        found[".".join(parts)] = path
    return found


def unit_of(module: str) -> str:
    """`reap.config.merge` -> `reap.config`; `reap.errors` -> `reap.errors`; `reap` -> `reap`."""
    return ".".join(module.split(".")[:2])


def imports(module: str, path: Path, known: set[str]) -> list[tuple[int, str]]:
    """(line, imported module) for every import of reap code in one file, including imports inside functions."""
    package = module if path.name == "__init__.py" else module.rpartition(".")[0]
    found = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parts = package.split(".")
                base = ".".join(parts[: len(parts) - node.level + 1] + ([node.module] if node.module else []))
            # `from reap import cli` imports the module reap.cli; `from reap import __version__` imports from reap.
            names = [f"{base}.{alias.name}" if f"{base}.{alias.name}" in known else base for alias in node.names]
        else:
            continue
        found += [(node.lineno, name) for name in names if name == "reap" or name.startswith("reap.")]
    return found


def test_the_layer_table_is_readable():
    units = [unit for _layer, unit in table_rows()]
    assert units, f"no layer table between {BEGIN} and {END} in {DOC}"
    assert sorted(u for u in set(units) if units.count(u) > 1) == [], "units listed twice"
    not_units = [u for u in units if u != "reap" and not re.fullmatch(r"reap\.\w+", u)]
    assert not_units == [], "a unit is `reap`, a package or a top-level module, such as `reap.config`"


def test_every_unit_is_in_the_layer_table():
    layers = {unit: layer for layer, unit in table_rows()}
    missing = sorted({unit_of(module) for module in modules()} - set(layers))
    assert missing == [], f"add these to the layer table in docs/architecture.md: {missing}"


def test_imports_only_point_to_lower_layers():
    layers = {unit: layer for layer, unit in table_rows()}
    found = modules()
    wrong = []
    for module, path in found.items():
        unit = unit_of(module)
        if unit not in layers:
            continue  # test_every_unit_is_in_the_layer_table reports it
        for line, name in imports(module, path, set(found)):
            target = unit_of(name)
            if target == unit:
                continue
            if target not in layers or layers[target] >= layers[unit]:
                wrong.append(
                    f"{path.relative_to(ROOT)}:{line}: {unit} (layer {layers[unit]}) imports {target} (layer {layers.get(target, 'none')})"
                )
    assert wrong == [], "imports must point to a lower layer (docs/architecture.md#layers):\n" + "\n".join(wrong)
```

The test reads the files with `ast` and imports none of them, so it also sees imports inside functions,
such as the ones in `cli.main` and `cli.commands`.

- [x] **Step 2: Run it**

Run: `uv run pytest tests/test_architecture.py -v`
Expected: 3 passed. impl-01's units are `reap`, `reap.__main__`, `reap.cli`, `reap.commands`,
`reap.config`, `reap.context`, `reap.device`, `reap.errors` and `reap.workspace`, and each imports only
units at lower layers.

If `test_imports_only_point_to_lower_layers` fails, fix the import, not the table. Change the table only
when the design changes, and then change `docs/architecture.md` first.

- [x] **Step 3: Prove it bites**

The test passed on its first run, so check that it can fail. Make two temporary changes:

1. Create an empty `src/reap/scratch.py`.
2. Append `from reap.cli import main` to `src/reap/errors.py`.

Run: `uv run pytest tests/test_architecture.py -v`
Expected: 2 failed, 1 passed:
- `test_every_unit_is_in_the_layer_table` names `reap.scratch`;
- `test_imports_only_point_to_lower_layers` names `src/reap/errors.py:<line>: reap.errors (layer 0) imports reap.cli (layer 8)`.

Run only this file while the changes are in place. The new import in `errors.py` is circular at runtime,
so other tests would fail for an unrelated reason.

Undo both changes: delete `src/reap/scratch.py` and the appended line. Run the test again.
Expected: 3 passed.

- [x] **Step 4: Run the whole suite**

Run: `uv run pytest -v`
Expected: every test passes.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add tests/test_architecture.py
git commit -m "test: enforce the layer table in docs/architecture.md"
```
