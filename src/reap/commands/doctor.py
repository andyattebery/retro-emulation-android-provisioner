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
        configured = user.get("extra_apks", {}).get("dir", builtin.defaults["extra_apks"]["dir"])
        folder = ctx.workspace.extra_apks_dir(configured)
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
