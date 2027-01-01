"""`reap doctor` (docs/topics/cli.md#commands)."""

from __future__ import annotations

from dataclasses import dataclass

from reap.commands.common import connected, load_configs, why_unusable
from reap.config.library import command_words
from reap.config.settings import named_secrets
from reap.errors import NetError, ReapError, SecretError
from reap.install.wanted import extra_apk_files
from reap.library.tool import starts
from reap.secrets import Secrets


@dataclass(frozen=True)
class Check:
    ok: bool
    name: str
    detail: str


def add_parser(sub) -> None:
    sub.add_parser("doctor", help="check adb, devices, network and the workspace")


def _secrets_checks(ctx, builtin, user) -> list[Check]:
    """One line for the secrets, or one for each that is wrong (docs/topics/configuration.md#secrets). No command is run: it could ask you
    to unlock something."""
    secrets = Secrets(ctx.workspace.secrets_path)
    named = dict.fromkeys(value for tier in (user, *user.get("profiles", [])) for value in named_secrets(tier, builtin.apps).values())
    wrong = [why for value in named if (why := secrets.missing(value)) is not None]
    said = "your config names none"
    if named:
        said = f"{len(named)} named in your config"
        if commands := sum(value.startswith("command:") for value in named):
            said += f", {commands} by a command, which wasn't run"
    if ctx.workspace.secrets_path.exists():
        try:
            said += f"; {len(secrets.named())} in {ctx.workspace.secrets_path}"
        except SecretError as exc:
            wrong.append(str(exc))
    return [Check(False, "secrets", why) for why in dict.fromkeys(wrong)] or [Check(True, "secrets", said)]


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
                hint = why_unusable(entry)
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
            picked = f", system_set {user['system_set']}" if "system_set" in user else ""
            checks.append(Check(True, "config", f"{ctx.workspace.config_path} ({len(enabled)} systems enabled by name at top level{picked})"))
        else:
            checks.append(Check(True, "config", "no config.yaml (built-in defaults only)"))
        checks += _secrets_checks(ctx, builtin, user)
        configured = user.get("extra_apks", {}).get("dir", builtin.defaults["extra_apks"]["dir"])
        folder = ctx.workspace.extra_apks_dir(configured)
        if not folder.is_dir():
            checks.append(Check(True, "extra-apks", "no folder (no extra APKs)"))
        else:
            try:  # the same listing `plan` installs from, so the count agrees with it
                count = len(extra_apk_files(folder))
                checks.append(Check(True, "extra-apks", f"{folder} ({count} APKs)"))
            except OSError as exc:
                checks.append(Check(False, "extra-apks", f"{folder}: can't list the extra APKs ({exc.strerror or exc})"))
        named = [tier.get("library", {}).get("command") for tier in (user, *user.get("profiles", []))]
        for command in dict.fromkeys(command for command in named if command is not None):
            why = starts(command_words(command))
            checks.append(Check(why is None, "library", f"{command}: {why or 'starts'}"))
    return checks


def network_checks(ctx) -> list[Check]:
    checks = []
    try:
        limit = ctx.http.get_json("https://api.github.com/rate_limit")["resources"]["core"]
        left = f"{limit['remaining']} of {limit['limit']} API requests left"
    except NetError as exc:
        checks.append(Check(False, "github", f"api.github.com not reachable: {exc}"))
    except (KeyError, TypeError, ValueError):
        checks.append(Check(False, "github", "api.github.com sent an unexpected rate_limit answer"))
    else:
        token = "with GITHUB_TOKEN" if ctx.http.has_token else "anonymous; set GITHUB_TOKEN for more"
        checks.append(Check(True, "github", f"{left} ({token})"))
    try:
        ctx.http.get("https://buildbot.libretro.com/nightly/android/latest/arm64-v8a/.index-extended")
        checks.append(Check(True, "buildbot", "buildbot.libretro.com reachable"))
    except NetError as exc:
        checks.append(Check(False, "buildbot", f"not reachable: {exc}"))
    return checks


def run(ctx, args) -> int:
    checks = local_checks(ctx) + network_checks(ctx)
    for check in checks:
        print(f"{'ok  ' if check.ok else 'FAIL'}  {check.name}: {check.detail}", file=ctx.out)
    return 0 if all(check.ok for check in checks) else 1
