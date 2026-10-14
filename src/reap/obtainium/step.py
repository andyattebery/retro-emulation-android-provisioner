"""The Obtainium import step (docs/topics/obtainium.md#import, docs/architecture.md#steps)."""

from __future__ import annotations

from reap.device.facts import package_info
from reap.install.step import AppsPlan
from reap.obtainium.link import pack_link, send
from reap.run import DeviceRun, Outcome, StepPlan

SKIPPED = "Obtainium import skipped: Obtainium is not installed"
# Why the pack is sent (docs/topics/obtainium.md#when-it-is-sent). `plan` prints the reason under the import line.
REIMPORT = "--reimport"
NOT_SENT = "not sent to this device before"
NOT_INSTALLED = "Obtainium isn't installed yet, and a new install starts with an empty app list"
REINSTALLED = "Obtainium was reinstalled (its firstInstallTime changed), so its app list is empty"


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
        if sent.get("variant") != run.pack.variant:
            return f"the variant changed from {sent.get('variant')}"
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
            return StepPlan(self.name)
        lines = [
            f"  {'import':<16} pack {run.pack.tag} ({run.pack.variant}) into Obtainium; you tap Continue in its Import apps dialog",
            f"  {'':<16} {reason}",
        ]
        return StepPlan(self.name, data=pack_link(run.pack.published), lines=lines, changes=True)

    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
        if not plan.changes:
            return []
        package = run.values["apps"]["obtainium"]["package"]
        if package not in run.installed:  # its install failed
            return [Outcome(False, "obtainium import: Obtainium isn't installed, so the pack was not sent")]
        error = send(run.device, plan.data)
        if error:
            return [Outcome(False, f"obtainium import: {error}")]
        info = package_info(run.device, package)
        run.state.record_obtainium_import(run.pack.tag, run.pack.variant, info.first_install_time if info else None)
        message = f"sent pack {run.pack.tag} to Obtainium. Tap Continue in its Import apps dialog; reap can't check that you did."
        return [Outcome(True, message, pending=True)]
