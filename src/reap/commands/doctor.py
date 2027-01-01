"""`reap doctor` (docs/topics/cli.md#commands)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from reap.commands.common import connected, load_configs, why_unusable
from reap.config.library import command_words
from reap.config.secrets import OBTAINIUM_TOKEN
from reap.config.settings import named_secrets
from reap.errors import NetError, ReapError, SecretError
from reap.install.wanted import extra_apk_files
from reap.library.tool import starts
from reap.secrets import Secrets

RATE_LIMIT = "https://api.github.com/rate_limit"  # asking it costs nothing of the allowance
TOKEN_CHECK = ".".join(OBTAINIUM_TOKEN)
_ONE_WORD = re.compile(r"[\x21-\x7e]+")  # GitHub would pass over a space at a token's end, and Obtainium may not


@dataclass(frozen=True)
class Check:
    ok: bool
    name: str
    detail: str


def add_parser(sub) -> None:
    sub.add_parser("doctor", help="check adb, devices, network and the workspace")


def _named(builtin, user) -> list[dict[tuple[str, ...], str]]:
    """The secrets each of your tiers names, whichever device it is for."""
    return [named_secrets(tier, builtin.apps) for tier in (user, *user.get("profiles", []))]


def _secrets_checks(ctx, tiers, secrets: Secrets) -> list[Check]:
    """One line for the secrets, or one for each that is wrong (docs/topics/configuration.md#secrets). No command is run: it could ask you
    to unlock something."""
    named = dict.fromkeys(value for tier in tiers for value in tier.values())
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


def _left(http) -> str:
    """How much is left of GitHub's allowance for the token `http` has."""
    limit = http.get_json(RATE_LIMIT)["resources"]["core"]
    return f"{limit['remaining']} of {limit['limit']} API requests left"


def _token_checks(ctx, tokens: list[str], secrets: Secrets) -> list[Check]:
    """What GitHub says of each different token your config has for Obtainium (docs/topics/obtainium.md#your-github-token), asked with that token
    and never with reap's own. One that can't be looked up is in the secrets lines, and no command is run."""
    checks, names = [], {}
    for named in dict.fromkeys(tokens):
        if secrets.missing(named) is not None:
            continue
        if named.startswith("command:"):
            checks.append(Check(True, TOKEN_CHECK, f"{named}: not asked about, since doctor runs no command"))
        else:
            names.setdefault(secrets.look_up(named), []).append(named)
    for token, same in names.items():
        ok, said = _asked(ctx.http, token)
        said = said.replace(token, "(the token)")  # an answer or a redirect could quote it back
        checks.append(Check(ok, TOKEN_CHECK, f"{' and '.join(same)}: {said}"))
    return checks


def _asked(http, token: str) -> tuple[bool, str]:
    """Whether GitHub takes a token, and what to say of it."""
    if not _ONE_WORD.fullmatch(token):
        return False, "GitHub wasn't asked: it holds a character no token has, such as a space or a line break"
    try:
        return True, f"GitHub takes it; {_left(http.with_token(token))}"
    except NetError as exc:
        if exc.status == 401:
            return False, "GitHub refuses it: it's mistyped, has expired or was revoked"
        return False, f"GitHub couldn't be asked: {exc}"
    except (KeyError, TypeError, ValueError):
        return False, "api.github.com sent an unexpected rate_limit answer"


def local_checks(ctx, secrets: Secrets) -> tuple[list[Check], list[str]]:
    """What needs no network, and the tokens your config names for Obtainium."""
    checks, tokens = [], []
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
        tiers = _named(builtin, user)
        tokens = [tier[OBTAINIUM_TOKEN] for tier in tiers if OBTAINIUM_TOKEN in tier]
        checks += _secrets_checks(ctx, tiers, secrets)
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
    return checks, tokens


def network_checks(ctx, tokens: list[str], secrets: Secrets) -> list[Check]:
    checks = []
    try:
        left = _left(ctx.http)
    except NetError as exc:
        checks.append(Check(False, "github", f"api.github.com not reachable: {exc}"))
    except (KeyError, TypeError, ValueError):
        checks.append(Check(False, "github", "api.github.com sent an unexpected rate_limit answer"))
    else:
        token = "with GITHUB_TOKEN" if ctx.http.has_token else "anonymous; set GITHUB_TOKEN for more"
        checks.append(Check(True, "github", f"{left} ({token})"))
    checks += _token_checks(ctx, tokens, secrets)
    try:
        ctx.http.get("https://buildbot.libretro.com/nightly/android/latest/arm64-v8a/.index-extended")
        checks.append(Check(True, "buildbot", "buildbot.libretro.com reachable"))
    except NetError as exc:
        checks.append(Check(False, "buildbot", f"not reachable: {exc}"))
    return checks


def run(ctx, args) -> int:
    secrets = Secrets(ctx.workspace.secrets_path)
    checks, tokens = local_checks(ctx, secrets)
    checks += network_checks(ctx, tokens, secrets)
    for check in checks:
        print(f"{'ok  ' if check.ok else 'FAIL'}  {check.name}: {check.detail}", file=ctx.out)
    return 0 if all(check.ok for check in checks) else 1
