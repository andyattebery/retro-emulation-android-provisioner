"""The Obtainium import step (docs/topics/obtainium.md#import, docs/architecture.md#steps)."""

from __future__ import annotations

from reap.device.facts import package_info
from reap.install.step import AppsPlan
from reap.obtainium.link import LinkTooLong, pack_links, send
from reap.pack.fetch import asset_name
from reap.run import Asked, DeviceRun, Outcome, StepPlan

SKIPPED = "Obtainium import skipped: Obtainium is not installed"
# Why the pack is sent (docs/topics/obtainium.md#when-it-is-sent). `plan` prints the reason under the import line.
REIMPORT = "--reimport"
NOT_SENT = "not sent to this device before"
NOT_INSTALLED = "Obtainium isn't installed yet, and a new install starts with an empty app list"
REINSTALLED = "Obtainium was reinstalled (its firstInstallTime changed), so its app list is empty"


def _by_hand(tag: str, why: Exception) -> str:
    """The pack can't be sent: why, and the pack's own way in (docs/topics/obtainium.md#how-long-a-link-can-be)."""
    return (
        f"obtainium import: pack {tag} can't be sent: {why}. On the device, download {asset_name(tag)} from"
        f" https://github.com/RJNY/Obtainium-Emulation-Pack/releases/tag/{tag} and choose it in Obtainium under Import/export,"
        " Obtainium import. Then set `obtainium.import: false`, so reap stops trying"
    )


def _tap(count: int) -> str:
    """The tap an import of `count` links needs."""
    return f"Continue in its Import apps dialog{f' {count} times, once for each part' if count > 1 else ''}"


def _sent_before(run: DeviceRun) -> Asked:
    """The tap for a pack sent on an earlier run, which reap can't see (docs/topics/writing.md#what-is-yours-to-do)."""
    sent = run.state.data["obtainium_import"]
    try:
        count = len(pack_links(run.pack.published))  # the pack that was sent: another tag would be due
    except LinkTooLong:
        count = 1
    return Asked("obtainium", f"tap {_tap(count)}, if you haven't (pack {sent['tag']}, sent {sent['sent_at'][:10]});"
                              " reap apply --reimport opens it again", unseen=True)


class ObtainiumImportStep:
    name = "obtainium import"

    def __init__(self, reimport: bool = False):
        self._reimport = reimport

    def _due(self, run: DeviceRun, package: str) -> str | None:
        """Why the pack is sent in this run, the first reason that holds; None when it isn't sent."""
        if self._reimport:
            return REIMPORT
        sent = run.state.data.get("obtainium_import")
        if not sent:
            return NOT_SENT
        # Not installed yet: the apps step installs it in this run. dumpsys not finding it counts the same, as it does
        # for RetroArch's cores (reap.cores.plan.effective_record).
        info = package_info(run.device, package) if package in run.installed else None
        if info is None:
            return NOT_INSTALLED
        # An empty firstInstallTime (dumpsys printed none) is compared like any other value, so the record settles.
        if info.first_install_time != sent.get("obtainium_first_install_time"):
            return REINSTALLED
        if sent.get("tag") != run.pack.tag:
            return f"the pack tag changed from {sent.get('tag')}"
        return None

    def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
        if not run.values["obtainium"]["import"]:
            return StepPlan(self.name)
        apps: AppsPlan = earlier["apps"].data
        package = run.values["apps"]["obtainium"]["package"]
        if package not in apps.installed_after(run.installed):
            return StepPlan(self.name, notes=[SKIPPED])
        reason = self._due(run, package)
        if reason is None:
            return StepPlan(self.name, asked=[_sent_before(run)])
        try:
            links = pack_links(run.pack.published)
        except LinkTooLong as exc:
            problem = _by_hand(run.pack.tag, exc)
            asked = Asked("obtainium", problem.removeprefix("obtainium import: "), unseen=False)
            return StepPlan(self.name, problems=[problem], asked=[asked])
        parts, each = (f" in {len(links)} parts, since it's too long for one link", ", once for each") if len(links) > 1 else ("", "")
        lines = [
            f"  {'import':<16} pack {run.pack.tag} into Obtainium{parts}; you tap Continue in its Import apps dialog{each}",
            f"  {'':<16} {reason}",
        ]
        return StepPlan(self.name, data=links, lines=lines, changes=True)

    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
        if not plan.changes:
            return []
        package = run.values["apps"]["obtainium"]["package"]
        if package not in run.installed:  # its install failed
            return [Outcome(False, "obtainium import: Obtainium isn't installed, so the pack was not sent")]
        count = len(plan.data)
        for number, link in enumerate(plan.data, 1):
            error = send(run.device, link)
            if error:
                part = f", part {number} of {count}" if count > 1 else ""
                return [Outcome(False, f"obtainium import{part}: {error}")]
        info = package_info(run.device, package)
        run.state.record_obtainium_import(run.pack.tag, info.first_install_time if info else None)
        parts = f" in {count} parts" if count > 1 else ""
        message = (f"sent pack {run.pack.tag} to Obtainium{parts}. Tap {_tap(count)};"
                   " reap can't check that you did.")
        return [Outcome(True, message, pending=True)]
