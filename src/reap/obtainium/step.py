"""The Obtainium import step (docs/topics/obtainium.md#import, docs/architecture.md#steps)."""

from __future__ import annotations

from reap.install.step import AppsPlan
from reap.obtainium.link import pack_link, send
from reap.run import DeviceRun, Outcome, StepPlan

SKIPPED = "Obtainium import skipped: Obtainium is not installed"


class ObtainiumImportStep:
    name = "obtainium import"

    def __init__(self, reimport: bool = False):
        self._reimport = reimport

    def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
        if not run.values["obtainium"]["import"]:
            return StepPlan(self.name)
        apps: AppsPlan = earlier["apps"].data
        if run.values["apps"]["obtainium"]["package"] not in apps.installed_after(run.installed):
            return StepPlan(self.name, notes=[SKIPPED])
        sent = run.state.data.get("obtainium_import") or {}
        if sent.get("tag") == run.pack.tag and not self._reimport:
            return StepPlan(self.name)
        line = f"  {'import':<16} pack {run.pack.tag} ({run.pack.variant}) into Obtainium; you tap Import on the device"
        return StepPlan(self.name, data=pack_link(run.pack.published), lines=[line], changes=True)

    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
        if not plan.changes:
            return []
        if run.values["apps"]["obtainium"]["package"] not in run.installed:  # its install failed
            return [Outcome(False, "obtainium import: Obtainium isn't installed, so the pack was not sent")]
        error = send(run.device, plan.data)
        if error:
            return [Outcome(False, f"obtainium import: {error}")]
        run.state.record_obtainium_import(run.pack.tag)
        message = f"sent pack {run.pack.tag} to Obtainium. Tap Import on the device; reap can't check that you did."
        return [Outcome(True, message, pending=True)]
