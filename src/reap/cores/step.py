"""The cores step (docs/topics/retroarch.md, docs/architecture.md#steps)."""

from __future__ import annotations

from dataclasses import dataclass

from reap.buildbot.fetch import fetch_core
from reap.buildbot.index import IndexCache
from reap.cores.plan import CORE_CHANGES, CorePlan, effective_record, plan_cores, wanted_cores
from reap.cores.sideload import first_launch, sideload
from reap.device.facts import package_info
from reap.errors import DeviceError, ReapError
from reap.install.apply import NOT_ATTEMPTED
from reap.install.step import AppsPlan
from reap.net import Http
from reap.run import DeviceRun, Outcome, StepPlan


@dataclass(frozen=True)
class CoreWork:
    package: str
    abi: str
    cores: list[CorePlan]


def _lines(cores: list[CorePlan]) -> list[str]:
    """One line per core, then its reason, as the apps step prints an app's. A failed core's reason is in `problems`."""
    lines = []
    for c in cores:
        lines.append(f"  {c.action + ' core':<16} {c.core:<14} {c.build or '-'}")
        if c.reason and c.action != "failed":
            lines.append(f"  {'':<16} {'':<14} {c.reason}")
    return lines


class CoresStep:
    name = "cores"

    def __init__(self, http: Http, reinstall: bool = False):
        self._http = http
        self._index = IndexCache(http)
        self._reinstall = reinstall

    def _problem(self, message: str) -> StepPlan:
        return StepPlan(self.name, failed=True, problems=[message])

    def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
        if not wanted_cores(run.values):
            return StepPlan(self.name)
        apps: AppsPlan = earlier["apps"].data
        retroarch = apps.get("retroarch")
        if retroarch is None:
            failure = apps.failure("retroarch")
            if failure:
                return self._problem(f"cores: RetroArch failed: {failure}")
            return self._problem("cores: RetroArch is not in the plan, so no core can be installed")
        if retroarch.outcome == "blocked":
            return self._problem("cores: RetroArch is blocked, so no core can be installed")
        info = package_info(run.device, retroarch.package)
        if info and info.primary_cpu_abi not in ("", "null"):
            abi = info.primary_cpu_abi
        else:
            abi = next((a for a in run.facts.abis if a in retroarch.apk.abis), run.facts.abis[0])
        record = effective_record(run.state.data, info.first_install_time if info else None)
        # Installed with another firstInstallTime: RetroArch was reinstalled, and the recorded cores went with its data.
        recorded = (run.state.data["retroarch"] or {}).get("first_install_time")
        dropped = (run.state.data["cores"] or {}) if info is not None and info.first_install_time != recorded else {}
        try:
            crcs = self._index.crcs(abi)
        except ReapError as exc:  # a CoreError: "could not read the core index for <abi>: ..."
            return self._problem(f"cores: {exc}")
        cores = plan_cores(run.values, crcs, run.facts.gles_major, record, self._reinstall, dropped)
        changes = any(c.action in CORE_CHANGES for c in cores)
        lines = _lines(cores)
        if changes:  # applying starts RetroArch and force-stops it, which closes a game left open (retroarch.md#procedure)
            lines.append(f"  {'warning':<16} installing cores closes RetroArch: save any game in progress first")
        return StepPlan(
            self.name,
            data=CoreWork(retroarch.package, abi, cores),
            lines=lines,
            changes=changes,
            failed=any(c.action == "failed" for c in cores),
            problems=[f"core {c.core}: {c.reason}" for c in cores if c.action == "failed"],
        )

    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
        work = plan.data
        todo = [c for c in work.cores if c.action in CORE_CHANGES] if work else []
        if not todo:
            return []
        device = run.device
        if work.package not in run.installed:
            return [Outcome(False, "cores: RetroArch is not installed, so no core was installed")]
        info = package_info(device, work.package)
        if info and (run.state.data["retroarch"] or {}).get("first_install_time") != info.first_install_time:
            run.state.data["cores"] = {}
            run.state.data["retroarch"] = {"first_install_time": info.first_install_time}
            run.state.save()
        first_launch(device, work.package)
        outcomes = []
        for index, core in enumerate(todo):
            try:
                local = fetch_core(self._http, run.ctx.workspace.cache / "cores" / work.abi, work.abi, core.build, core.crc)
                ok, message = sideload(device, work.package, local, core.build)
            except DeviceError as exc:  # adb lost the device: sideload returns a failed push or start as the core's own
                outcomes.append(Outcome(False, f"core {core.core} ({core.build}): {exc}"))
                outcomes += [Outcome(False, f"core {rest.core} ({rest.build}): {NOT_ATTEMPTED}") for rest in todo[index + 1 :]]
                break
            except ReapError as exc:  # what fetch_core raises for one core: it fails, the rest go on
                ok, message = False, str(exc)
            if ok:
                run.state.record_core(core.core, core.build, core.crc)
                run.state.save()
            outcomes.append(Outcome(ok, f"core {core.core} ({core.build}): {message}"))
        return outcomes
