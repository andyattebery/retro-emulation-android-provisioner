"""The apps and grants steps (docs/topics/install.md, docs/architecture.md#steps)."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Callable, Iterator, Mapping

from reap.apk.inspect import ApkInfo, inspect_apk
from reap.errors import DeviceError, ReapError
from reap.install.apply import apply_apps
from reap.install.cache import ApkCache
from reap.install.grants import apply_grant, needed_grants
from reap.install.plan import CHANGES, AppPlan, InstalledSigners, decide
from reap.install.wanted import Want, wanted_apps
from reap.net import Http
from reap.pack.resolve import Resolver
from reap.run import DeviceRun, Outcome, StepPlan

# Checks a download against something its source publishes. Returns a warning ("" when verified),
# or raises ReapError to refuse the download.
Verifier = Callable[[Http, str, ApkInfo], str]


@dataclass(frozen=True)
class AppsPlan:
    """The apps step's plan as later steps read it. They ask it about apps rather than reading AppPlan fields.

    `failures` holds each wanted app that has no plan, by app key, with the problem that stopped it. A key in
    neither `items` nor `failures` is an app the device doesn't want.
    """

    items: tuple[AppPlan, ...]
    failures: Mapping[str, str] = field(default_factory=dict)

    def __iter__(self) -> Iterator[AppPlan]:
        return iter(self.items)

    def get(self, key: str) -> AppPlan | None:
        return next((app for app in self.items if app.want.key == key), None)

    def failure(self, key: str) -> str | None:
        """Why a wanted app has no plan; None when it has one, or isn't wanted."""
        return self.failures.get(key)

    def installed_after(self, installed: dict[str, int]) -> dict[str, int]:
        """What the device should have once the apps step has run: `installed`, plus every install and upgrade."""
        return {**installed, **{app.package: app.apk.version_code for app in self.items if app.outcome in CHANGES}}


def take_over(wants: list[Want], extras: Mapping[Path, ApkInfo]) -> tuple[list[Want], list[str]]:
    """An extra APK whose package is a pack or source app's expected package is installed instead of that app,
    and takes over its key and its hold, so grants and later steps find it under the key, and a held app stays
    held. The extras are read before anything is resolved, so the app replaced is never resolved or downloaded,
    and whether its source answers doesn't matter. Two extras with one package are left to settle_packages,
    which stops them both.

    `extras` holds every extra in `wants`, read. Returns the wants left, and notes for `plan`.
    """
    by_package: dict[str, list[Want]] = {}
    for want in wants:
        if want.kind == "extra":
            by_package.setdefault(extras[want.path].package, []).append(want)
    kept, notes = [], []
    takes: dict[Path, Want] = {}  # extra file -> the app it replaces
    for want in wants:
        same = by_package.get(want.expected_package or "", []) if want.kind != "extra" else []
        if len(same) == 1:
            notes.append(f"{want.key} ({want.expected_package}) is replaced by extra-apks/{same[0].path.name}")
            takes.setdefault(same[0].path, want)
            continue
        kept.append(want)
    return [_in_place_of(takes[w.path], w) if w.kind == "extra" and w.path in takes else w for w in kept], notes


def _in_place_of(app: Want, extra: Want) -> Want:
    """The extra that replaces `app`: it takes over the app's key and hold."""
    return replace(extra, key=app.key, hold=app.hold)


def _points_at_another_app(plan: AppPlan) -> bool:
    """Blocked because its APK isn't the app's expected package and its entry has no `allowIdChange`: the pack
    entry now points at a different app. An `allowIdChange` app blocked for another reason, such as SDK or ABI,
    isn't this."""
    entry = plan.want.entry
    allowed = entry is not None and entry.allow_id_change
    return plan.outcome == "blocked" and plan.want.expected_package not in (None, plan.package) and not allowed


def settle_packages(plans: list[AppPlan]) -> tuple[list[AppPlan], dict[str, str], list[str]]:
    """What take_over can't see before downloading: an extra APK with the package of a pack or source app's
    downloaded APK (one with `allowIdChange`, or no expected package) is installed instead of it, and takes over
    its key and its hold. The extra was planned as itself, without the hold, so the caller plans a held one again.
    Two extras with one package is a problem: reap can't tell which was meant, so neither is installed, nor the
    app they share the package with. An app whose pack entry now points at a different app keeps its
    block, which is a safety check: an extra with that other app's package never replaces it, and a clash over
    that package doesn't stop it.

    Returns the plans kept, the apps a clash stops (app key -> problem), and notes for `plan`.
    """
    extras: dict[str, list[AppPlan]] = {}
    for plan in plans:
        if plan.want.kind == "extra":
            extras.setdefault(plan.package, []).append(plan)
    clashing = [package for package, same in extras.items() if len(same) > 1]  # in file-name order
    stopped: dict[str, str] = {}
    for package in clashing:
        names = [p.want.key for p in extras[package]]
        problem = f"{', '.join(names[:-1])} and {names[-1]} are both {package}; keep one in extra-apks/"
        stopped.update({p.want.key: problem for p in plans if p.package == package and not _points_at_another_app(p)})
    kept, notes = [], []
    takes: dict[str, Want] = {}  # package -> the app its extra replaces
    for plan in plans:
        if _points_at_another_app(plan):
            kept.append(plan)
        elif plan.package in clashing:
            continue
        elif plan.want.kind != "extra" and plan.package in extras:
            (extra,) = extras[plan.package]
            notes.append(f"{plan.want.key} ({plan.package}) is replaced by extra-apks/{extra.want.path.name}")
            takes.setdefault(plan.package, plan.want)
        else:
            kept.append(plan)
    kept = [
        replace(p, want=_in_place_of(takes[p.package], p.want)) if p.want.kind == "extra" and p.package in takes else p
        for p in kept
    ]
    return kept, stopped, notes


def _lines(plans: list[AppPlan]) -> list[str]:
    """One line per app, naming where its APK comes from (docs/topics/pack.md: never hidden)."""
    lines = []
    for app in plans:
        installed = "-" if app.installed_code is None else str(app.installed_code)
        line = f"  {app.outcome:<16} {app.want.key:<14} {app.package:<34} {installed} -> {app.apk.version_code} ({app.apk.version_name})"
        source = f"extra-apks/{app.want.path.name}" if app.want.kind == "extra" else app.source_url
        if source:
            line += f"  from {source}"
        lines.append(line)
        if app.reason:
            lines.append(f"  {'':<16} {'':<14} {app.reason}")
        if app.warning:
            lines.append(f"  {'':<16} {'':<14} warning: {app.warning}")
    return lines


class AppsStep:
    name = "apps"

    def __init__(self, http: Http, verifiers: dict[str, Verifier] | None = None):
        self._http = http
        self._resolver = Resolver(http)
        self._verifiers = dict(verifiers or {})

    def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
        workspace, values = run.ctx.workspace, run.values
        wants, wanted_problems = wanted_apps(values, run.pack, workspace.extra_apks_dir(values["extra_apks"]["dir"]))
        problems = [str(p) for p in wanted_problems]
        failures = {p.key: str(p) for p in wanted_problems if p.key}
        cache = ApkCache(workspace.cache / "apks", self._http)
        signers = InstalledSigners(run.device, workspace.cache / "signers" / run.facts.serial)
        extras: dict[Path, ApkInfo] = {}  # local files, read first so that they can replace apps before any download
        for want in [w for w in wants if w.kind == "extra"]:
            try:
                extras[want.path] = inspect_apk(want.path)
            except ReapError as exc:
                failures[want.key] = f"{want.key}: {exc}"
                problems.append(failures[want.key])
        wants, notes = take_over([w for w in wants if w.kind != "extra" or w.path in extras], extras)
        plans: list[AppPlan] = []
        for want in wants:
            try:
                plans.append(self._plan_app(run, want, cache, signers, extras))
            except DeviceError:  # adb failing, as on a lost device, belongs to no one app: the pipeline stops the device
                raise
            except ReapError as exc:  # resolving, downloading, reading or checking an app fails only that app
                failures[want.key] = f"{want.key}: {exc}"
                problems.append(failures[want.key])
        plans, stopped, settled = settle_packages(plans)
        # An extra held by settle_packages was decided before it took the hold, so a held extra is decided again
        # (one held by take_over comes out the same). A held app never reaches the signer check, so this asks the
        # device nothing.
        updates_on = run.values["updates"]["apps"]
        plans = [
            decide(p.want, p.apk, p.apk_path, p.source_url, run.installed, run.facts, updates_on, signers)
            if p.want.kind == "extra" and p.want.hold else p
            for p in plans
        ]
        notes += settled
        failures.update(stopped)
        problems += list(dict.fromkeys(stopped.values()))  # one line per clash, however many apps it stops
        return StepPlan(
            self.name,
            data=AppsPlan(tuple(plans), failures),
            lines=_lines(plans),
            changes=any(p.outcome in CHANGES for p in plans),
            failed=bool(problems) or any(p.outcome == "blocked" for p in plans),
            problems=problems,
            notes=[*run.pack.skipped, *notes],
        )

    def _plan_app(
        self, run: DeviceRun, want: Want, cache: ApkCache, signers: InstalledSigners, extras: Mapping[Path, ApkInfo]
    ) -> AppPlan:
        if want.kind == "extra":
            path, url, apk = want.path, None, extras[want.path]
        else:
            url = self._resolver.resolve(want.entry, run.facts.abis).url
            path = cache.fetch(url)  # the plan holds this exact file: apply installs it, and names it if it must go
            apk = inspect_apk(path)
        verify = self._verifiers.get(want.key)
        verify_warning = verify(self._http, url, apk) if verify and url else ""
        app = decide(want, apk, path, url, run.installed, run.facts, run.values["updates"]["apps"], signers)
        if verify_warning:
            app = replace(app, warning="; ".join(w for w in (app.warning, verify_warning) if w))
        return app

    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
        cache = ApkCache(run.ctx.workspace.cache / "apks", self._http)
        return [Outcome(r.ok, f"{r.plan.want.key}: {r.message}") for r in apply_apps(run.device, plan.data, run.state, cache)]


class GrantsStep:
    name = "grants"

    def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
        grants = needed_grants(run.device, earlier["apps"].data)
        lines = [f"  {'grant':<16} {g.package} {g.name}" for g in grants]
        return StepPlan(self.name, data=grants, lines=lines, changes=bool(grants))

    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
        outcomes = []
        for grant in plan.data:
            if grant.package not in run.installed:  # its install failed: nothing that needs the app is attempted
                message = f"grant {grant.name} to {grant.package}: not granted, because the app isn't installed"
                outcomes.append(Outcome(False, message))
                continue
            try:
                apply_grant(run.device, grant)
            except DeviceError as exc:  # fails only this grant; a lost device is caught by the next step's adb call
                outcomes.append(Outcome(False, f"grant {grant.name} to {grant.package}: {exc}"))
                continue
            outcomes.append(Outcome(True, f"granted {grant.name} to {grant.package}"))
        return outcomes
