"""Runs the steps for each device, in one declared order (docs/architecture.md#steps)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from reap.config.resolve import resolve
from reap.cores.step import CoresStep
from reap.device.facts import DeviceFacts, installed_packages
from reap.errors import ReapError
from reap.install.step import AppsStep, GrantsStep
from reap.obtainium.step import ObtainiumImportStep
from reap.pack.fetch import fetch_pack
from reap.run import DeviceRun, Outcome, Step, StepPlan
from reap.settings.step import SettingsStep
from reap.state import DeviceState


@dataclass
class DevicePlan:
    """One device's plan. With `error` set, planning stopped there: the device is reported and never applied.
    `run` is None when it stopped before the steps, for example on the pack or the installed packages."""

    facts: DeviceFacts
    run: DeviceRun | None
    steps: dict[str, StepPlan]
    error: str | None = None

    @property
    def changes(self) -> bool:
        return self.error is None and any(s.changes for s in self.steps.values())

    @property
    def failed(self) -> bool:
        return self.error is not None or any(s.failed or s.problems for s in self.steps.values())


def default_steps(ctx, args) -> list[Step]:
    """The pipeline, in docs/topics/install.md#order-of-an-apply order. The order lives here and nowhere else."""
    return [
        AppsStep(ctx.http),
        GrantsStep(),
        CoresStep(ctx.http, reinstall=getattr(args, "reinstall_cores", False)),
        SettingsStep(move_files=getattr(args, "move_files", False)),
        ObtainiumImportStep(reimport=getattr(args, "reimport", False)),
    ]


def _load_state(path: Path) -> DeviceState:
    """A state file reap can't read stops this device, naming the file (docs/topics/install.md#state-and-cache)."""
    try:
        return DeviceState.load(path)
    except (OSError, ValueError) as exc:
        raise ReapError(f"{path}: reap's record of this device can't be read ({getattr(exc, 'strerror', None) or exc})") from exc


def plan_device(ctx, device, facts: DeviceFacts, builtin, user, steps: list[Step]) -> DevicePlan:
    """A ReapError, before the steps or in one, stops planning this device only (install.md#order-of-an-apply)."""
    try:
        resolved = resolve(builtin, user, facts)
        values = resolved.values
        pack = fetch_pack(ctx.http, ctx.workspace.cache / "packs", values["pack"]["version"])
        state = _load_state(ctx.workspace.device_dir(facts.serial) / "state.json")
        run = DeviceRun(ctx, device, facts, resolved, pack, installed_packages(device), state)
    except ReapError as exc:
        return DevicePlan(facts, None, {}, error=str(exc))
    plans: dict[str, StepPlan] = {}
    for step in steps:
        try:
            plans[step.name] = step.plan(run, dict(plans))
        except ReapError as exc:
            return DevicePlan(facts, run, plans, error=f"{step.name}: {exc}")
    return DevicePlan(facts, run, plans)


def apply_device(plan: DevicePlan, steps: list[Step]) -> list[Outcome]:
    """Each step in order. A ReapError stops this device, and what was already done is still returned."""
    run = plan.run
    run.state.record_pack(run.pack.tag)
    run.state.save()
    outcomes: list[Outcome] = []
    for index, step in enumerate(steps):
        earlier = {s.name: plan.steps[s.name] for s in steps[:index]}
        try:
            if index:
                # Earlier steps changed the device: each step's apply sees what is installed now.
                run.installed = installed_packages(run.device)
            outcomes += step.apply(run, plan.steps[step.name], earlier)
        except ReapError as exc:
            rest = ", ".join(s.name for s in steps[index + 1 :])
            outcomes.append(Outcome(False, f"{step.name}: {exc}" + (f"; stopped, so {rest} did not run" if rest else "")))
            break
        finally:
            run.state.save()
    return outcomes


def render_plan(plan: DevicePlan) -> str:
    facts = plan.facts
    header = f"{facts.serial} ({facts.manufacturer} {facts.model})"
    lines = [header + (f": pack {plan.run.pack.tag}" if plan.run else "")]
    for step_plan in plan.steps.values():
        lines += step_plan.lines
    for step_plan in plan.steps.values():
        lines += [f"  {'note':<16} {note}" for note in step_plan.notes]
        lines += [f"  {'problem':<16} {problem}" for problem in step_plan.problems]
    if plan.error:
        lines.append(f"  {'problem':<16} {plan.error}; planning stopped, so nothing is applied to this device")
    if not plan.changes and not plan.failed:
        lines.append("  nothing to do")
    return "\n".join(lines)


def render_outcomes(serial: str, outcomes: list[Outcome]) -> str:
    return "\n".join([f"{serial}:"] + [f"  {'ok  ' if o.ok else 'FAIL'}  {o.message}" for o in outcomes])
